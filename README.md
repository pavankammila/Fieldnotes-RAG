# Fieldnotes | Ask Wonderland

Explore Lewis Carroll’s *Alice’s Adventures in Wonderland* and an original reading guide. Compare the same model with and without retrieval, then inspect the passages sent to it.

## Deploy on Render Free

1. Use a free GroqCloud account and create a key at [Groq Console](https://console.groq.com/keys). Keep billing disabled. Only enter the key into the Render secret field. Never commit keys or share them in chat.
2. Upload the **contents** of the extracted fieldnotes folder to your preferred GitHub repository. Check that render.yaml, render-build.sh, app.py and docs/ are at the repository root. Exclude data/, .venv/ and secrets.
3. In the [Render Dashboard](https://dashboard.render.com/) choose **New → Blueprint**, connect the GitHub account and select your repository. Use the root render.yaml. Enter the secret when prompted for GROQ_API_KEY. Review the plan and proceed only if it says **Free**. For an existing service add the key under Environment and check the instance type manually.
4. Wait for Live. Open the assigned URL and append /api/library. Expect 13 files, 106 passages and local=false. Return to the homepage, leave comparison enabled and submit the preset question. Check that the retrieved answer contains MOSS-7319 and the plain answer does not. Inspect the top passage.

The build downloads MiniLM and creates a Chroma index from the committed Markdown files. No persistent disk is required. Free services can sleep after inactivity. The first visit may take time. See [Render limits](https://render.com/docs/free) and [Groq quotas](https://console.groq.com/docs/rate-limits). The public demo accepts one generation request at a time. Anyone with the link can use your quota. Comparison uses two calls. A missing key or provider error leaves the search results visible. If a model is retired, set GROQ_MODEL to a supported chat model on your free plan.

Questions and the three retrieved excerpts go to Groq for generation. Keep sensitive data out of this demo. API keys remain on the server.

## Run locally

Use Python 3.12. From the project directory in Windows PowerShell run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_models.py
$env:GROQ_API_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "Groq key" -AsSecureString)).Password
.\.venv\Scripts\python.exe -m uvicorn app:app
```

On Linux or macOS set GROQ_API_KEY in the environment and run `bash run.sh`. Open http://127.0.0.1:8000. Omit the key for search only.

To reproduce the original offline run on a machine with a C++ compiler, install `llama-cpp-python==0.3.16` alongside the requirements, set LOCAL_QWEN=1 in your shell, rerun setup_models.py and run evaluate.py. Leave this variable unset on Render Free.

## With RAG vs. without RAG

The following capture and [evidence.json](evidence.json) come from the original local Qwen run. The free deployment uses Groq with the same retrieval pipeline. Its wording may differ.

**What is the Fieldnotes catalog code for the stopped clock reading session?**

| Qwen2.5-0.5B-Instruct | Actual response |
| --- | --- |
| Without retrieval | I don’t know. |
| With retrieval | **MOSS-7319** |

The first match, [guide-01](docs/guide.md), opens with “The Fieldnotes catalog code for the stopped clock reading session is MOSS-7319.” The question contains no code. The baseline has no access to the file. Both runs used the same model and temperature. See the [recorded run](evidence.json) for the exact source text.

![Fieldnotes comparison with the highest-ranked passage expanded](preview.png)

## How it works

1. **Load** — Each Markdown file begins with a title. The remaining text is split at sentence and paragraph boundaries, preserving chapter order. Whole sentences repeat up to 75 WordPiece tokens across boundaries. A long unbroken sentence falls back to token offsets. In this edition the median is 426 tokens, with a range of 93–440 including short chapter endings.
2. **Embed** — [MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) runs through ONNX Runtime. Each title and passage is encoded in windows of up to 240 tokens. Mean pooling across content tokens and L2 normalization give one 384-dimensional vector per passage. This keeps the ends of longer passages in the index.
3. **Retrieve** — [Chroma](https://docs.trychroma.com/) persists text, filenames, passage numbers and vectors in `data/db`. The same encoder maps questions to vectors. For this small collection Chroma returns cosine distances across the index. Each passage gets a hybrid score of `1 − distance + 0.35 × BM25 / maximum BM25` (zero keyword bonus if nothing matches). The three highest scores win. The UI shows cosine and raw BM25 separately. This full scan is intended for small libraries. A score measures similarity and cannot establish whether a claim is true.
4. **Generate** — Groq serves llama-3.1-8b-instant by default at temperature zero. In retrieval mode, the prompt includes all three excerpts with IDs, the closest last, and asks for a brief answer using only the evidence. The optional baseline gets only the question and an instruction to answer from memory. The app displays the actual retrieved sources independently of the generated text.

## Reproduce the checks

Stop the server first. With the virtual environment activated, run

```bash
python -m unittest -v
python evaluate.py --search
python evaluate.py
```

The last command requires a key or local Qwen and writes evaluation-run.json containing both responses and the full retrieved text. It checks for the guide code in the grounded response, its absence in the baseline and supporting text in the top three for each question. Model wording may vary across machines.

| Question topic | Rank of supporting text |
| --- | ---: |
| Reading session code | 1 |
| Croquet mallets | 1 |
| Six o’clock | 1 |
| Tart theft | 1 |
| Rabbit’s pocket | 1 |
| Bottle label | 3 |

**5/6 top one · 6/6 top three.** The bottle question illustrates why the test checks an entire supporting phrase. Chapter four says there was *no* label this time and still mentions “DRINK ME.” Pure cosine search put the actual chapter one label at rank 79. Adding BM25 brought it into the prompt at rank three. These are development examples used to refine retrieval, not a held-out benchmark.

## Bring your own documents

Add or replace UTF-8 files in `docs/` with a single title line followed by body text, then restart. A hash of the filenames and contents selects a fresh collection when the corpus changes. Old collections remain on disk. To clear them, stop the server and remove only `data/db/`. The example questions and evaluation are specific to the bundled edition. Keep private documents out of Git and run the app on localhost.

## Sources and limitations

- [Project Gutenberg ebook 11](https://www.gutenberg.org/ebooks/11), Lewis Carroll, *Alice’s Adventures in Wonderland*, public domain in the US. The [UTF-8 text](https://www.gutenberg.org/cache/epub/11/pg11.txt) was split into 12 chapters with Markdown headings, omitting the front matter and distribution footer. The novel contributes 26,429 whitespace-separated words including headings. Check local copyright law outside the US.
- [The stopped clock](docs/guide.md) is an original project reading exercise. Its catalog code is fictional and specific to this edition.
- The generator may invent details, particularly when the answer is absent. Retrieval always returns the closest available passages. Verify the excerpts before quoting anything. The six checks measure evidence retrieval on selected questions, not general answer accuracy.
