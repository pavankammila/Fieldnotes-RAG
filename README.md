# Fieldnotes | Ask Wonderland

### Explore. Retrieve. Discover.

An interactive Retrieval-Augmented Generation (RAG) application inspired by Lewis Carroll's *Alice's Adventures in Wonderland*.

**Fieldnotes** demonstrates how retrieval can transform an ordinary language model into an evidence-grounded question-answering system. Explore the novel alongside an original reading guide, compare responses from the same model with and without retrieval, and inspect the exact passages supplied to the model.

**[Live Demo](https://fieldnotes-0c50.onrender.com/)** · **[Groq Console](https://console.groq.com/keys)** · **[Render Deployment](https://dashboard.render.com/)**

---

## ✨ What makes Fieldnotes different?

Most language models answer questions using information encoded in their training. However, they cannot reliably recall information from documents they have never encountered.

Fieldnotes explores this limitation through a practical RAG implementation.

| Without RAG | With RAG |
|---|---|
| Answers from model memory | Answers using retrieved documents |
| Cannot access private catalog information | Retrieves relevant passages |
| May respond with "I don't know" | Can answer using supplied evidence |
| No inspectable document context | Displays the actual retrieved passages |

### Key features

- **Dual-mode comparison:** Compare the same language model with and without retrieval.
- **Semantic search:** Find relevant passages using MiniLM embeddings.
- **Hybrid retrieval:** Combine cosine similarity and BM25 keyword relevance.
- **Evidence inspection:** Examine the top three retrieved passages, their source files, and ranking information.
- **Grounded generation:** Provide retrieved excerpts to the model as its answer context.
- **Document extensibility:** Replace or add your own Markdown documents.
- **Cloud deployment:** Deploy on Render's free instance type without requiring persistent storage.
- **Privacy-conscious API handling:** Keep provider credentials on the server rather than exposing them to the browser.

---

## 🖥️ Live Application

**Try the deployed application:**

https://fieldnotes-0c50.onrender.com/

The application includes an interactive comparison experience where you can submit a question and examine the difference between the baseline and retrieval-assisted responses.

### Try the experiment

Ask:

**"What is the Fieldnotes catalog code for the stopped clock reading session?"**

The expected result from the original local Qwen experiment:

| Configuration | Model response |
|---|---|
| Without retrieval | I don't know. |
| With retrieval | **MOSS-7319** |

The code is contained in the original reading guide, not in the question itself.

The baseline has no access to the guide. The retrieval-assisted configuration receives the relevant passage as context.

Both experiments used the same model and temperature.

*Note: The table documents the original local Qwen experiment. The deployed Groq model may produce different wording.*

---

## 📸 Application Preview

![Fieldnotes RAG comparison interface](preview.png)

The interface displays the comparison results and allows the highest-ranked retrieved passage to be expanded for inspection.

---

## 🧠 How Fieldnotes Works

Fieldnotes follows a four-stage Retrieval-Augmented Generation pipeline.

### 1. Load — Document Processing

The application loads Markdown documents from the `docs/` directory.

- Each document starts with a title.
- Text is divided at sentence and paragraph boundaries.
- Chapter order is preserved.
- Whole sentences overlap across passage boundaries by up to 75 WordPiece tokens.
- Long, unbroken sentences use token-offset fallback.

The resulting passages have a median length of 426 tokens, with a range of 93–440 tokens, including short chapter endings.

### 2. Embed — Semantic Representation

The application uses **all-MiniLM-L6-v2** through ONNX Runtime.

Each title and passage is encoded using windows of up to 240 tokens.

The embedding pipeline uses:

- Mean pooling across content tokens.
- L2 normalization.
- 384-dimensional vector representations.

This approach preserves information from longer passages instead of relying exclusively on their opening text.

### 3. Retrieve — Hybrid Search

Chroma stores the document passages, source filenames, passage numbers, and embeddings.

When a user submits a question:

1. The question is converted into an embedding.
2. Chroma calculates cosine distances across the document collection.
3. BM25 calculates keyword relevance.
4. Both signals are combined into a hybrid score.
5. The three highest-scoring passages are selected.

**Hybrid scoring formula:**

`Hybrid Score = (1 − Cosine Distance) + 0.35 × (BM25 / Maximum BM25)`

The keyword contribution becomes zero when no keyword matches are available.

The interface displays cosine similarity and raw BM25 scores separately.

### 4. Generate — Evidence-Grounded Answers

Groq provides the language model inference.

The default model is:

`llama-3.1-8b-instant`

In retrieval mode, the application sends:

- The user's question.
- Three retrieved document excerpts.
- Passage identifiers.
- Instructions to answer briefly using only the supplied evidence.

The closest passage is placed last in the prompt.

In baseline mode, the model receives only the question and instructions to answer from its existing knowledge.

The application displays retrieved evidence independently of the generated response, making it possible to inspect what the model actually received.

---

## 📊 Retrieval Evaluation

The original offline experiment used `Qwen2.5-0.5B-Instruct` to evaluate retrieval quality.

### Supporting passage ranking

| Question topic | Supporting passage rank |
|---|---:|
| Reading session code | 1 |
| Croquet mallets | 1 |
| Six o'clock | 1 |
| Tart theft | 1 |
| Rabbit's pocket | 1 |
| Bottle label | 3 |

<details>
<summary><strong>Evaluation results</strong></summary>

- **5/6** questions retrieved supporting evidence at rank one.
- **6/6** questions retrieved supporting evidence within the top three.

</details>

### Why hybrid retrieval matters

The bottle-label question illustrates an important retrieval challenge.

Chapter four states that there was no label this time, while still mentioning the words "DRINK ME".

Pure cosine search ranked the actual chapter-one label passage at position 79.

Adding BM25 improved its ranking and brought the relevant passage into the top three.

This demonstrates why combining semantic similarity with keyword matching can improve retrieval performance.

**Important:** These are development examples used to refine the retrieval pipeline, not a held-out benchmark. The results measure evidence retrieval on selected questions, not general answer accuracy.

The original local experiment is documented in `evidence.json`.

---

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.12 |
| Backend | FastAPI |
| Language model inference | Groq API |
| Default LLM | Llama 3.1 8B Instant |
| Embedding model | all-MiniLM-L6-v2 |
| Embedding runtime | ONNX Runtime |
| Vector database | Chroma |
| Keyword retrieval | BM25 |
| Document format | Markdown |
| Deployment | Render |

---

## 🚀 Deployment Guide — Render Free

You can deploy Fieldnotes using a free GroqCloud account and a Render Free web service.

### Prerequisites

- GitHub account
- GroqCloud account
- Render account
- Project files extracted locally

### Step 1 — Create a Groq API key

1. Open [Groq Console](https://console.groq.com/keys).
2. Create a new API key.
3. Keep billing disabled.
4. Store the key securely.

**Security:** Never commit your API key to GitHub or share it publicly. Enter it only into the Render environment secret field.

### Step 2 — Upload the project to GitHub

Upload the contents of the extracted Fieldnotes folder to your preferred GitHub repository.

Ensure the repository has this structure:

```text
fieldnotes/
│
├── app.py
├── render.yaml
├── render-build.sh
├── run.sh
├── setup_models.py
├── evaluate.py
├── requirements.txt
├── evidence.json
├── preview.png
│
├── docs/
│   ├── guide.md
│   └── ...
│
├── tests/
│   └── ...
│
└── README.md
```

Do not upload:

- `data/`
- `.venv/`
- API keys
- `.env` files
- Other private credentials

### Step 3 — Deploy using Render Blueprint

1. Visit the [Render Dashboard](https://dashboard.render.com/).
2. Select **New → Blueprint**.
3. Connect your GitHub account.
4. Select your Fieldnotes repository.
5. Use the `render.yaml` file at the repository root.
6. Enter your Groq API key when prompted for `GROQ_API_KEY`.
7. Review the deployment configuration.

**Important:** Proceed only when the instance type explicitly shows **Free**.

For an existing service, add the key under Environment and manually verify the instance type.

### Step 4 — Verify the deployment

Wait until the service becomes live.

Open the assigned Render URL and append:

`/api/library`

Expected response:

- 13 files
- 106 passages
- `local=false`

Return to the homepage and:

1. Keep comparison enabled.
2. Submit the stopped-clock question.
3. Verify that the retrieval-assisted answer contains `MOSS-7319`.
4. Verify that the baseline does not contain the code.
5. Expand and inspect the highest-ranked retrieved passage.

**Deployment complete!**

---

## 💻 Run Locally

### Requirements

- Python 3.12
- Git
- Internet connection for model downloads and Groq inference

### Windows — PowerShell

Navigate to the project directory and execute:

**1. Create a virtual environment**

```powershell
py -3.12 -m venv .venv
```

**2. Install dependencies**

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**3. Download and prepare embedding models**

```powershell
.\.venv\Scripts\python.exe setup_models.py
```

**4. Set your Groq API key securely**

```powershell
$env:GROQ_API_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "Groq key" -AsSecureString)).Password
```

**5. Start the application**

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app
```

Open:

http://127.0.0.1:8000

### Linux / macOS

Set `GROQ_API_KEY` in your shell environment and execute:

```bash
bash run.sh
```

Open:

http://127.0.0.1:8000

You can also omit the API key to use the search functionality without model generation.

---

## 🔬 Reproduce the Evaluation

To reproduce the original offline experiment, use a machine with a C++ compiler.

Install the local inference dependency:

```bash
pip install llama-cpp-python==0.3.16
```

Set the local Qwen environment variable:

```bash
LOCAL_QWEN=1
```

Rerun model preparation:

```bash
python setup_models.py
```

Stop the server before running the checks.

With your virtual environment activated:

**Run unit tests**

```bash
python -m unittest -v
```

**Run retrieval-only evaluation**

```bash
python evaluate.py --search
```

**Run complete evaluation**

```bash
python evaluate.py
```

The final command requires a Groq API key or the local Qwen configuration.

It generates:

`evaluation-run.json`

The evaluation checks:

- Whether the grounded answer contains the expected guide code.
- Whether the baseline avoids that code.
- Whether supporting evidence appears within the top three passages.

Model wording can vary between environments.

**Note:** Keep `LOCAL_QWEN` unset on Render Free.

---

## 📚 Bring Your Own Documents

Fieldnotes is not restricted to Alice's Adventures in Wonderland.

You can use it with your own Markdown documents.

### Adding documents

1. Open the `docs/` directory.
2. Add or replace UTF-8 Markdown files.
3. Include a single title line followed by the document body.
4. Restart the application.

The application calculates a hash from the filenames and document contents.

When the corpus changes, a fresh Chroma collection is selected automatically.

Older collections remain on disk.

To clear old collections manually:

1. Stop the application.
2. Remove only the `data/db/` directory.
3. Restart the application.

The bundled example questions and evaluation tests are specific to the original document collection.

**Privacy recommendation:** Keep private documents out of GitHub and run the application locally when working with sensitive information.

---

## ⚙️ Deployment Architecture and Limitations

### Render Free considerations

- The build downloads MiniLM and creates a Chroma index from the committed Markdown files.
- No persistent disk is required for the deployment workflow.
- Free services may sleep after periods of inactivity.
- The first visit may take longer because the service needs to start.
- The public demo accepts one generation request at a time.
- Anyone with the public URL can consume the shared API quota.
- Comparison mode requires two generation calls.

### Error handling

If the Groq API key is missing or the provider returns an error, search results remain visible.

If the default model is retired or unavailable, configure `GROQ_MODEL` with a supported chat model available on your free plan.

### Useful documentation

- [Render Free Instance Limits](https://render.com/docs/free)
- [Groq Rate Limits and Quotas](https://console.groq.com/docs/rate-limits)
- [Groq API Keys](https://console.groq.com/keys)
- [Chroma Documentation](https://docs.trychroma.com/)
- [MiniLM Model Documentation](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)

---

## 📖 Sources and Attribution

### 1. Alice's Adventures in Wonderland

**Author:** Lewis Carroll

**Source:** [Project Gutenberg — Ebook 11](https://www.gutenberg.org/ebooks/11)

The novel is public domain in the United States.

The UTF-8 source text was divided into 12 chapters with Markdown headings. The front matter and distribution footer were omitted.

The resulting edition contains 26,429 whitespace-separated words, including headings.

[Read the original UTF-8 text](https://www.gutenberg.org/cache/epub/11/pg11.txt)

Check the applicable copyright laws in your jurisdiction.

### 2. Original reading exercise

The stopped-clock reading session and catalog code `MOSS-7319` are original project exercises.

The catalog code is fictional and specific to this edition.

---

## ⚠️ Limitations and Responsible Use

Fieldnotes is an educational demonstration of Retrieval-Augmented Generation, not a production-grade knowledge system.

Keep the following limitations in mind:

- A language model may invent details, particularly when evidence is missing.
- Retrieval always returns the closest available passages, even when none are relevant.
- Similarity scores do not establish factual correctness.
- Generated responses should be checked against their retrieved evidence.
- Evaluation results represent selected development questions, not universal model performance.
- Questions and the three retrieved excerpts are sent to Groq for generation.

**Never submit sensitive or confidential information to the public demo.** API credentials remain server-side, but document content and user questions are processed by the configured inference provider.

---

## 🎯 Project Goal

Fieldnotes was created to demonstrate a fundamental idea in modern AI:

**A language model becomes more useful when it can access the right information at the right time.**

Rather than treating AI responses as unquestionable answers, Fieldnotes encourages users to inspect the evidence, understand retrieval, and compare what a model knows with what it can discover.

---

<p align="center">
  <strong>Fieldnotes | Ask Wonderland</strong><br/>
  Explore the story. Question the model. Follow the evidence.
</p>
