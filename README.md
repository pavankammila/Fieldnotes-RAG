# Fieldnotes | Ask Wonderland

A local reading room for Lewis Carroll’s *Alice’s Adventures in Wonderland*. Ask a question, compare two answers from the same small language model, then open the three passages it received. A custom reading guide gives us a test that knowing the famous book alone cannot solve.

## Deploy on Render

**Paid service** · The included [Blueprint](render.yaml) requests 1 CPU and 2 GB RAM. Check [Render pricing](https://render.com/pricing) before approving. The 512 MB tiers are too small for the bundled models. Local use remains free.

1. Extract the ZIP. Upload the contents of the fieldnotes folder to your chosen GitHub repository. Check that render.yaml, render-build.sh, requirements.txt, app.py and docs/ appear at the repository root. Keep data/, .venv/ and secrets out of Git.
2. In the [Render Dashboard](https://dashboard.render.com/), select **New → Blueprint**. Connect the GitHub account that owns the repository and grant access to this repository. Select it and use the default render.yaml path.
3. Review the service and cost. If the service name is taken, change the name in render.yaml. Approve only if you want to pay for hosting. The build installs dependencies, downloads verified weights and builds the Chroma index. Allow several minutes. No API keys or persistent disk are needed.
4. When Live, open the assigned URL. Append /api/library to check for 13 files and 106 passages. On the homepage submit the preset question and check for MOSS-7319 in the grounded answer. If it fails, check the first error in the build or service logs.

The URL is public. Only include documents intended for public access. This single-worker demo accepts one generation request at a time. Concurrent questions receive HTTP 429. The index is rebuilt from the committed documents on each build. Delete the service when you finish to stop future compute charges.

## Run locally

Use Python 3.12, a C++17 compiler and Make or Ninja. On Ubuntu 24.04 the system packages are `python3.12-venv build-essential cmake`. On macOS install the Xcode command line tools and Python 3.12. Allow several minutes for the first CPU build, model downloads (about 575 MB), and indexing. No API key, account or GPU required.

```bash
bash run.sh
```

Open **http://127.0.0.1:8000** once the server reports it is ready. Leave the comparison box checked and press **Ask library**. CPU inference can take several minutes on busy machines. Expand the first passage and compare its opening sentence with the answers. To restart offline after successful setup, use `.venv/bin/python -m uvicorn app:app`.

For manual setup, including Windows with Visual Studio C++ build tools, run these commands from the project directory. On Windows use `py -3.12` for the first command and activate with `.venv\Scripts\activate` in Command Prompt.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python setup_models.py
python engine.py "What did the Rabbit take from his waistcoat pocket?"
python -m uvicorn app:app
```

## With RAG vs. without RAG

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
4. **Generate** — [Qwen2.5-0.5B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) runs via llama.cpp on CPU at temperature zero. In retrieval mode, the prompt includes all three excerpts with IDs, the closest last, and asks for a brief answer using only the evidence. The optional baseline gets only the question and an instruction to answer from memory. The app displays the actual retrieved sources independently of the generated text.

## Reproduce the checks

Stop the server first. With the virtual environment activated, run

```bash
python -m unittest -v
python evaluate.py --search
python evaluate.py
```

The last command regenerates [evidence.json](evidence.json) containing both responses and the full retrieved text. It checks for the guide code in the grounded response, its absence in the baseline and supporting text in the top three for each question. Model wording may vary across machines.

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
- The generator is small and may invent details, particularly when the answer is absent. Retrieval always returns the closest available passages. Verify the excerpts before quoting anything. The six checks measure evidence retrieval on selected questions, not general answer accuracy.
