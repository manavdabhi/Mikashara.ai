# Mitakshara.ai

An offline, privacy-preserving legal document question-answering and statute cross-referencing assistant powered by FastAPI, LangChain, ChromaDB, Streamlit, and Ollama.

---

## Features

- **100% Privacy-Preserving & Offline:** Runs completely locally using Ollama and persistent ChromaDB. Client files and legal documents never leave your machine.
- **Dynamic Ollama Model Selection:** Choose any locally installed LLM and embedding model directly from the **Settings** page — no hardcoded model lock-in.
- **Grounded Legal Citations:** Responses cite exact document passages with `[Document: filename, Page: X]` references and source previews.
- **Statute Cross-Reference & Reverse Search:** Pre-seeded with key Indian and commercial statutes (Indian Contract Act 1872, Arbitration & Conciliation Act 1996, Information Technology Act 2000, Specific Relief Act 1963).
- **Clause-Aware Chunking & OCR Fallback:** Detects legal section markers (`Section`, `Article`, `Clause`, `§`) with PyMuPDF and Tesseract OCR fallback for scanned PDFs.
- **Multi-Page Streamlit UI:**
  - Dashboard
  - Upload & Cases
  - Document Q&A
  - Statute Cross-Reference
  - Document Library
  - Chat History
  - Settings (Ollama status & model selection)

---

## Architecture

```
User (Streamlit UI)  ──▶  FastAPI Backend (REST API)
                                │
        ┌───────────────────────┴───────────────────────┐
        ▼                                               ▼
RAG Pipeline (ChromaDB + SQLite)             LangChain (LCEL QA Chain)
        │                                               │
        └───────────────────────┬───────────────────────┘
                                ▼
                   Local Ollama Server
     (Selectable LLM & Embedding Models via Settings)
```

---

## Setup & Execution

### 1. Prerequisites

- Python 3.10+ (tested on Python 3.12)
- [Ollama](https://ollama.com/) installed and running locally
- Pull at least one chat model and one embedding model, for example:
  ```bash
  ollama pull llama3.2
  ollama pull nomic-embed-text
  ```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment (Optional)

Copy `.env.example` to `.env` and adjust defaults if needed:

```bash
cp .env.example .env
```

You can also switch between any installed Ollama models at runtime inside **Settings**.

### 4. Run the Application

**Backend API:**
```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
API docs are available at `http://127.0.0.1:8000/docs`.

**Streamlit Frontend:**
```bash
streamlit run app/main_app.py
```

On Windows, you can also launch both with `start.bat`.

---

## License

For educational and personal use.
