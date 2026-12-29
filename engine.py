"""Sentence-aware indexing and local evidence search."""

import hashlib
import math
import re
from collections import Counter
from pathlib import Path

import chromadb
import numpy as np
import onnxruntime as ort
from chromadb.config import Settings
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
QUESTION = "What is the Fieldnotes catalog code for the stopped clock reading session?"


def chunks(body, tokenizer):
    sentences = re.split(r"(?<=[.!?])\s+|(?<=[.!?]”)\s+|\n\s*\n", body.strip())
    units = []
    for sentence in sentences:
        line = " ".join(sentence.split())
        offsets = tokenizer.encode(line, add_special_tokens=False).offsets
        for start in range(0, len(offsets), 390):
            end = min(start + 390, len(offsets))
            units.append((line[offsets[start][0] : offsets[end - 1][1]], end - start))
    i = 0
    while i < len(units):
        j, size = i, 0
        while j < len(units) and size + units[j][1] <= 440:
            size += units[j][1]
            j += 1
        yield " ".join(x for x, _ in units[i:j])
        if j == len(units):
            break
        overlap = 0
        previous = i
        i = j
        while i > previous + 1 and overlap + units[i - 1][1] <= 75:
            i -= 1
            overlap += units[i][1]


def words(text):
    return re.findall(r"[^\W_]+", text.casefold())


class Library:
    def __init__(self):
        self.tokenizer = Tokenizer.from_file(str(DATA / "onnx/tokenizer.json"))
        self.tokenizer.no_padding()
        self.tokenizer.no_truncation()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        self.net = ort.InferenceSession(
            str(DATA / "onnx/model.onnx"), options, providers=["CPUExecutionProvider"]
        )
        self.client = chromadb.PersistentClient(
            path=str(DATA / "db"), settings=Settings(anonymized_telemetry=False)
        )
        files = sorted((ROOT / "docs").glob("*.md"))
        digest = hashlib.sha256(b"minilm-v1")
        rows = []
        for file in files:
            raw = file.read_text(encoding="utf8")
            digest.update((file.name + "\0" + raw).encode())
            title, _, body = raw.partition("\n")
            for n, passage in enumerate(chunks(body, self.tokenizer), 1):
                rows.append(
                    (
                        f"{file.stem}-{n:02}",
                        passage,
                        {"title": title.lstrip("# "), "file": file.name, "part": n},
                    )
                )
        if not rows:
            raise ValueError("Add Markdown documents with a title and body to docs/")
        self.db = self.client.get_or_create_collection(
            "pages-" + digest.hexdigest()[:16],
            metadata={"hnsw:space": "cosine"},
            embedding_function=None,
        )
        if self.db.count() != len(rows):
            for start in range(0, len(rows), 12):
                ids, texts, meta = zip(*rows[start : start + 12])
                vectors = [
                    self.embed(m["title"] + " " + t) for m, t in zip(meta, texts)
                ]
                self.db.upsert(
                    ids=list(ids),
                    documents=list(texts),
                    metadatas=list(meta),
                    embeddings=vectors,
                )
        self.terms = {i: Counter(words(t)) for i, t, _ in rows}
        self.df = Counter(w for counts in self.terms.values() for w in counts)
        self.avg = sum(c.total() for c in self.terms.values()) / len(rows)
        self.stats = {"files": len(files), "passages": len(rows)}

    def embed(self, text):
        ids = self.tokenizer.encode(text, add_special_tokens=False).ids
        vectors = []
        for i in range(0, len(ids), 240):
            x = np.array([[101] + ids[i : i + 240] + [102]], dtype=np.int64)
            hidden = self.net.run(
                None,
                {
                    "input_ids": x,
                    "attention_mask": np.ones_like(x),
                    "token_type_ids": np.zeros_like(x),
                },
            )[0]
            vectors.append(hidden[0, 1:-1])
        mean = np.concatenate(vectors).mean(axis=0)
        return (mean / np.linalg.norm(mean)).tolist()

    def search(self, question, k=3):
        if (
            not question.strip()
            or not self.tokenizer.encode(question, add_special_tokens=False).ids
        ):
            raise ValueError("Enter a question")
        # Score the whole small collection to retain rare lexical matches.
        count = self.db.count()
        result = self.db.query(
            query_embeddings=[self.embed(question)],
            n_results=count,
            include=["distances"],
        )
        cosine = {i: 1 - d for i, d in zip(result["ids"][0], result["distances"][0])}
        query = set(words(question))

        def bm25(key):
            c = self.terms[key]
            norm = 1.5 * (0.25 + 0.75 * c.total() / self.avg)
            return sum(
                math.log((count + 1) / (self.df[w] + 0.5)) * c[w] * 2.5 / (c[w] + norm)
                for w in query
                if c[w]
            )

        lexical = {i: bm25(i) for i in cosine}
        peak = max(lexical.values()) or 1

        def relevance(key):
            return cosine[key] + 0.35 * lexical[key] / peak

        ranked = sorted(cosine, key=relevance, reverse=True)[:k]
        hits = self.db.get(ids=ranked)
        docs = {
            i: dict(
                id=i, text=t, score=round(cosine[i], 4), bm25=round(lexical[i], 3), **m
            )
            for i, t, m in zip(hits["ids"], hits["documents"], hits["metadatas"])
        }
        return [docs[i] for i in ranked]


if __name__ == "__main__":
    import sys

    library = Library()
    print(library.stats)
    for hit in library.search(" ".join(sys.argv[1:]) or QUESTION):
        print(hit["id"], hit["title"], hit["score"], hit["text"][:240])
