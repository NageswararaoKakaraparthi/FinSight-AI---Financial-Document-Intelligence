# Implementation Plan
## FinSight AI — Financial Document Intelligence (RAG Platform)

This document details the phased engineering plan used to build, integrate, and ship **FinSight AI** across both the FastAPI + React full-stack architecture and Streamlit Community Cloud.

---

## Phase 1: Project Scaffolding & Environment Setup
- **Directory Layout:** Create `financial-rag/` with `backend/app/` (`routes/`, `services/`, `rag/`, `models/`, `utils/`), `backend/uploads/`, `backend/chroma_db/`, `backend/tests/`, `frontend/src/`, `sample_documents/`, `.streamlit/`, and `docs/`.
- **Dependencies:**
  - Backend environment (`backend/.venv` + `backend/requirements.txt`): `fastapi`, `uvicorn[standard]`, `pypdf`, `chromadb`, `langchain`, `langchain-core`, `langchain-text-splitters`, `langchain-google-genai`, `google-genai`, `sentence-transformers`, `reportlab`, `pytest`.
  - Root Streamlit Cloud manifest (`requirements.txt`): adds `streamlit`, `plotly`, `pandas`, and `pysqlite3-binary` (Linux).
  - Frontend (`frontend/package.json`): `react`, `react-dom`, `lucide-react`, `recharts`, `tailwindcss`, `vite`.
- **Configuration & Secrets:** Implement `AppConfig` (`backend/app/config.py`) supporting `.env`, environment variables, and `st.secrets`, plus `.env.example` and `.streamlit/secrets.toml.example` templates.

---

## Phase 2: PDF Ingestion & Vector Storage Pipeline
- **PDF Validation & Cleaning (`backend/app/utils/pdf_utils.py`):** Implement extension/signature/size checks, SHA-256 hashing, `pypdf` page extraction, hyphenation repair, and category auto-detection.
- **Metrics Extraction (`backend/app/utils/metrics_extractor.py`):** Implement regex-based financial row parser with scale detection (`billions`/`millions`/`thousands`) and column header year mapping.
- **Chunking & Embeddings (`backend/app/rag/chunker.py`, `embeddings.py`):** Configure LangChain `RecursiveCharacterTextSplitter` and dual embedding providers (`GoogleGenerativeAIEmbeddings` with `LocalSentenceTransformerEmbeddings` fallback).
- **ChromaDB Persistence (`backend/app/rag/vector_store.py`):** Implement `ChromaVectorStore` with cosine HNSW collections scoped per embedding model, batched `upsert`, metadata-filtered `similarity_search`, and `delete_document`.

---

## Phase 3: Grounded RAG Orchestration & FastAPI REST Layer
- **RAG Pipeline (`backend/app/rag/pipeline.py`):** Build `run_rag_query` with follow-up query condensation, similarity thresholding, strict anti-hallucination prompt (`FINANCIAL_SYSTEM_PROMPT`), citation formatting, and automatic `404 NOT_FOUND` fallback to `gemini-3.5-flash-lite`.
- **Persistence & Business Services (`backend/app/services/`):** Implement thread-safe `PersistentStore` (`storage.py`), `document_service.py`, `chat_service.py`, and `analytics_service.py`.
- **API Routes (`backend/app/routes/`):** Expose `/health`, `/upload`, `/documents`, `/documents/{document_id}`, `/documents/reindex`, `/chat`, `/chat/history`, `/analytics`, and `/settings` in `backend/app/main.py` with startup recovery for interrupted jobs.

---

## Phase 4: React + Tailwind SaaS Frontend
- **Theme & Layout (`frontend/tailwind.config.js`, `App.jsx`, `Sidebar.jsx`):** Build dark-navy (`#0B132B`) sidebar navigation, responsive mobile drawer, and live backend health telemetry.
- **5 Application Pages:**
  1. `DashboardPage.jsx`: KPI cards, document-verified `FinancialCharts.jsx` (Recharts), and recent document table.
  2. `DocumentLibraryPage.jsx`: Drag-and-drop PDF upload, category selector, search filter, and deletion controls.
  3. `AssistantPage.jsx`: ChatGPT-style conversational interface, document scope filter pills, sample question prompts, and live **Source References** panel.
  4. `InsightsPage.jsx`: Recharts visualizations, extracted metric provenance table, and executive brief generator.
  5. `SettingsPage.jsx`: Model/provider selection, threshold slider, chunking inputs, and re-index action.
- **API Integration (`frontend/src/services/api.js`, `vite.config.js`):** Proxy `/api` to `http://127.0.0.1:8000` with explicit proxy failure diagnostics.

---

## Phase 5: Streamlit Cloud (`*.streamlit.app`) Port & Sample Corpus
- **Streamlit Application (`streamlit_app.py`):** Port all 5 pages using Plotly charts, dark-navy CSS styling, `st.chat_message` + Source References panel, `pysqlite3` Linux shim, path auto-detection for `backend/app/`, and a 1-click **Load Sample Financial PDFs** action.
- **Sample Financial PDFs (`sample_documents/generate_samples.py`):** Generate 5 realistic multi-statement PDFs (Annual Report, Income Statement, Balance Sheet, Cash Flow Statement, Equity Research Report).

---

## Phase 6: Verification, Hardening & Documentation
- **Automated Tests:** Create `backend/tests/test_api_and_rag.py` and `backend/tests/test_streamlit_app.py`.
- **Verification:** Run `pytest`, `vite build`, and live Uvicorn + Streamlit health checks; publish clean repository to GitHub (excluding secrets) and verify Streamlit Cloud boot.
