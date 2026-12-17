# FinSight AI — Financial Document Intelligence (RAG Platform)

A production-style **Retrieval-Augmented Generation (RAG)** web application built with **React, Tailwind CSS, Recharts, FastAPI, LangChain, PyPDF, ChromaDB, and Google Gemini** that enables analysts and stakeholders to upload financial PDFs and ask context-grounded questions with exact document references and page citations.

---

## 1. Project Overview & Problem Statement

### Problem Statement
Financial analysts, auditors, and researchers routinely navigate dense annual reports, 10-K filings, balance sheets, income statements, cash flow statements, and equity research reports spanning hundreds of pages. Manual keyword search misses semantic nuances, while generic ungrounded LLMs risk fabricating financial numbers or citing nonexistent sources.

### Objectives
- Ingest financial PDF documents, extract clean page-by-page text, and preserve document/page provenance.
- Generate semantic vector embeddings and persist them in **ChromaDB** with duplicate prevention.
- Retrieve relevant context chunks above a configurable similarity threshold before invoking **Gemini** via **LangChain**.
- Produce transparent, context-grounded answers with inline citations (`[Document Name, Page X]`) and a dedicated **Source References** panel.
- Visualize **only verified financial metrics** extracted directly from uploaded documents (never simulated or hardcoded analytics).

---

## 2. System Architecture

```text
┌─────────────────────────────────────────────────────────────────────────┐
│                        React + Tailwind + Recharts                      │
│  Dashboard │ Document Library │ AI Assistant │ Financial Insights │Cfg  │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │ REST API (JSON / Multipart PDF)
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                             FastAPI Backend                             │
│  /upload  │  /documents  │  /chat  │  /analytics  │  /settings  │/health│
└───────────┬──────────────────────────────────────────────┬──────────────┘
            │ Ingestion Pipeline                           │ Query Pipeline
            ▼                                              ▼
┌───────────────────────────┐                ┌────────────────────────────┐
│ PyPDF Page Text Extraction│                │ Query Reformulation (Chat) │
│ Text Cleaning & Category  │                │ Query Embedding Generation │
│ LangChain Text Splitter   │                │ ChromaDB Cosine Retrieval  │
│ Financial Metrics Parser  │                │ Threshold Filtering        │
└───────────┬───────────────┘                └─────────────┬──────────────┘
            │                                              │
            ▼                                              ▼
┌───────────────────────────┐                ┌────────────────────────────┐
│ Embeddings (Gemini /      │                │ LangChain Prompt + Gemini  │
│ SentenceTransformer)      │                │ LLM Grounded Synthesis     │
│        ▼                  │                │        ▼                   │
│ ChromaDB Persistent Store │◄───────────────│ Answer + Page Citations    │
└───────────────────────────┘                └────────────────────────────┘
```

### RAG Workflow
1. **PDF Upload & Validation**: Validates `.pdf` extension, `%PDF-` signature, size limit, and SHA-256 hash to prevent duplicate indexing.
2. **Text Extraction & Cleaning**: Extracts text per page using `pypdf`, rejoins hyphenated line wraps, and preserves numerical/tabular formatting.
3. **Chunking**: Uses LangChain `RecursiveCharacterTextSplitter` with configurable `chunk_size` and `chunk_overlap`, attaching `document_id`, `document_name`, `page_number`, and `chunk_index`.
4. **Embedding & Vector Storage**: Embeds chunks with `GoogleGenerativeAIEmbeddings` (or local `SentenceTransformer` fallback when `EMBEDDING_PROVIDER=local` / no API key) and persists vectors in `backend/chroma_db/` using cosine similarity.
5. **Semantic Retrieval & Thresholding**: Embeds user queries (with conversation history contextualization for follow-ups), queries ChromaDB, and filters results below `similarity_threshold`.
6. **Context-Grounded Generation**: Passes retrieved excerpts to Gemini (`ChatGoogleGenerativeAI`) with strict anti-hallucination instructions. If no context meets the threshold, the assistant explicitly reports insufficient information.

---

## 3. Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, Vite, Tailwind CSS, Lucide React Icons, Recharts |
| **Backend** | Python, FastAPI, Uvicorn, Pydantic |
| **RAG Orchestration** | LangChain (`langchain`, `langchain-core`, `langchain-text-splitters`, `langchain-google-genai`) |
| **LLM & Embeddings** | Google Gemini API (`gemini-3.5-flash-lite`), `GoogleGenerativeAIEmbeddings` (`models/gemini-embedding-001`), `SentenceTransformer` (`all-MiniLM-L6-v2` fallback) |
| **Vector Store** | ChromaDB (`PersistentClient` with cosine similarity) |
| **PDF Parsing** | PyPDF (`pypdf`) |

---

## 4. Project Structure

```text
financial-rag/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint & CORS/lifespan
│   │   ├── config.py                # Environment & runtime settings
│   │   ├── models/schemas.py        # Pydantic API & domain models
│   │   ├── routes/                  # /upload, /documents, /chat, /analytics, /health, /settings
│   │   ├── services/                # Document, chat, analytics, persistent JSON store
│   │   ├── rag/                     # Embeddings, LangChain chunker, ChromaDB store, RAG pipeline
│   │   └── utils/                   # Logging, PDF validation/cleaning, financial metrics parser
│   ├── chroma_db/                   # Persisted ChromaDB vector collections
│   ├── uploads/                     # Uploaded PDF storage
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/              # Sidebar, FinancialCharts (Recharts)
│   │   ├── pages/                   # Dashboard, DocumentLibrary, Assistant, Insights, Settings
│   │   ├── services/api.js          # Backend API client
│   │   └── App.jsx
│   ├── package.json
│   └── vite.config.js
├── sample_documents/
│   ├── generate_samples.py          # Script to generate realistic financial test PDFs
│   ├── Aurora_Cloud_2025_Annual_Report.pdf
│   └── Aurora_Cloud_Q4_2025_Equity_Research.pdf
└── README.md
```

---

## 5. Installation & Setup

### Option A: Deploy on Streamlit Community Cloud (`share.streamlit.io` / `*.streamlit.app`)

This repository includes a full Streamlit application (`streamlit_app.py`), root `requirements.txt`, and `.streamlit/config.toml` ready for one-click deployment to **Streamlit Community Cloud**:

1. Push the `financial-rag/` directory to a GitHub repository.
2. Go to [share.streamlit.io](https://share.streamlit.io/) and click **New app**.
3. Select your GitHub repository, branch, and set **Main file path** to:
   ```text
   streamlit_app.py
   ```
4. Click **Advanced settings → Secrets** and add your Gemini API key (see `.streamlit/secrets.toml.example`):
   ```toml
   GEMINI_API_KEY = "your_actual_gemini_api_key"
   ```
5. Click **Deploy** — your app will be live on `https://<your-app>.streamlit.app`.

To run the Streamlit app locally:
```bash
cd financial-rag
.\backend\.venv\Scripts\streamlit.exe run streamlit_app.py
```

---

### Option B: Run Full-Stack React + FastAPI Locally

### Prerequisites
- Python 3.10+ (tested on Python 3.14)
- Node.js 18+ and npm
- A Google Gemini API key from Google AI Studio

### Step 1: Configure Backend Environment
```bash
cd financial-rag/backend
cp .env.example .env
```
Edit `backend/.env` and set your Gemini API key:
```env
GEMINI_API_KEY=your_actual_gemini_api_key
```
> **Security Note**: `.env` is read exclusively on the Python backend. API keys are never exposed to the frontend bundle.

### Step 2: Install & Run Backend
```bash
cd financial-rag/backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
API documentation is available at `http://localhost:8000/docs`.

### Step 3: Install & Run Frontend
```bash
cd financial-rag/frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## 6. Sample Documents & Example Questions

Sample financial PDFs are included in `sample_documents/` (generated via `sample_documents/generate_samples.py`). Upload `Aurora_Cloud_2025_Annual_Report.pdf` and `Aurora_Cloud_Q4_2025_Equity_Research.pdf` via the **Document Library** page, then test these questions in the **AI Financial Assistant**:

1. *What was the company's total revenue in 2025?*
2. *Compare revenue and net profit across two financial years.*
3. *What are the company's major liabilities?*
4. *Explain the company's cash flow position.*
5. *What was the year-over-year revenue growth?*
6. *Summarize the management discussion section.*
7. *Identify the major financial risks mentioned in the report.*

---

## 7. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/upload` | Upload and index a financial PDF (`multipart/form-data`) |
| `GET` | `/documents` | List all uploaded documents and indexing metadata |
| `DELETE` | `/documents/{document_id}` | Delete PDF, ChromaDB vectors, and extracted metrics |
| `POST` | `/chat` | Ask a question with optional document scope and history |
| `GET` | `/analytics` | Return KPI totals and document-verified chart series |
| `GET` | `/health` | Service, Gemini API key, and ChromaDB health check |
| `GET` / `PUT` | `/settings` | View and update RAG chunking/retrieval settings |

---

## 8. Screenshots

> Run the application locally and capture screenshots of the 5 pages (`Dashboard`, `Document Library`, `AI Financial Assistant`, `Financial Insights`, `Settings`) to include in your academic report or repository documentation.

---

## 9. Future Enhancements

- OCR integration (Tesseract / Gemini Vision) for scanned image-only financial PDFs.
- Hybrid BM25 + dense vector re-ranking for dense financial table lookups.
- Multi-user authentication and role-based document workspaces.
- Side-by-side PDF page preview highlighting exact cited passages.
