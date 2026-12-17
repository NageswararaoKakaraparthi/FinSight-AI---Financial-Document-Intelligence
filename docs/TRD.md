# Technical Requirements Document (TRD)
## FinSight AI — Financial Document Intelligence (RAG Platform)

**Version:** 1.0  
**Architecture Style:** Modular Monolith RAG Engine with Dual Presentation Layers (React + FastAPI REST API and Streamlit Cloud App)

---

## 1. System Architecture

```text
┌─────────────────────────────────────┐    ┌─────────────────────────────────────┐
│   React 18 + Tailwind + Recharts    │    │    Streamlit Cloud UI (5 Pages)     │
│  (frontend/src/, Vite Proxy /api)   │    │  (streamlit_app.py, Plotly Charts)  │
└──────────────────┬──────────────────┘    └──────────────────┬──────────────────┘
                   │ HTTP REST (JSON / Multipart)             │ Direct Python Calls
                   ▼                                          │
┌─────────────────────────────────────┐                       │
│     FastAPI Server (port 8000)      │                       │
│ /upload /documents /chat /analytics │                       │
│       /health   /settings           │                       │
└──────────────────┬──────────────────┘                       │
                   │                                          │
                   └──────────────────┬───────────────────────┘
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                       Shared Backend Services & RAG Core                        │
│  document_service.py │ chat_service.py │ analytics_service.py │ storage.py      │
│  pdf_utils.py │ metrics_extractor.py │ chunker.py │ embeddings.py │ pipeline.py │
└──────────────────┬──────────────────────────────────────────┬───────────────────┘
                   │                                          │
                   ▼                                          ▼
┌─────────────────────────────────────┐    ┌─────────────────────────────────────┐
│    ChromaDB PersistentClient        │    │   Google Gemini API (LangChain)     │
│  (backend/chroma_db/, Cosine HNSW)  │    │  ChatGoogleGenerativeAI & Embeddings│
└─────────────────────────────────────┘    └─────────────────────────────────────┘
```

---

## 2. Technology Stack & Dependencies

| Component | Technology / Package | Purpose |
|---|---|---|
| **Web Frontend** | React 18, Vite 6, Tailwind CSS 3, Lucide React, Recharts 2 | 5-page responsive SaaS UI & interactive financial charts |
| **Cloud UI** | Streamlit (`>=1.50.0`), Plotly, Pandas | Single-process UI for `*.streamlit.app` deployment |
| **Backend API** | Python (3.10+ / 3.14), FastAPI, Uvicorn, Pydantic v2 | Typed REST API, validation, CORS, lifespan hooks |
| **RAG Orchestration** | `langchain`, `langchain-core`, `langchain-text-splitters`, `langchain-google-genai` | Chunking, prompt templates, history condensation, LLM chains |
| **LLM & Embeddings** | `google-genai`, Gemini (`gemini-3.5-flash-lite` default), `models/gemini-embedding-001`, `sentence-transformers` (`all-MiniLM-L6-v2`) | Grounded answer generation & dual-mode vector embeddings |
| **Vector Store** | `chromadb` (`PersistentClient`), `pysqlite3-binary` (Linux) | Persistent cosine-similarity vector indexing & filtered queries |
| **PDF Extraction** | `pypdf`, `reportlab` (sample generation) | Page-by-page PDF text extraction & test PDF generation |

---

## 3. Data & Storage Design

### 3.1 Persistent JSON Store (`backend/app/data/store.json`)
Protected by a `threading.Lock` in `PersistentStore` (`backend/app/services/storage.py`):
- `documents`: Map of `document_id` → `DocumentRecord` (`filename`, `file_size_bytes`, `file_hash`, `document_type`, `status`, `page_count`, `chunk_count`, `embedding_collection`, `uploaded_at`, `error_message`, `extracted_metrics_count`).
- `metrics`: List of `ExtractedMetric` (`metric_key`, `metric_label`, `period`, `value`, `unit`, `document_id`, `document_name`, `page_number`, `evidence_snippet`).
- `chat_turns`: Most recent 200 `StoredChatTurn` items (`id`, `session_id`, `question`, `answer`, `sources`, `model_used`, `insufficient_context`, `timestamp`).
- `total_questions_asked`: Monotonic counter for dashboard telemetry.

### 3.2 Runtime Settings (`backend/app/data/settings.json`)
Managed by `AppConfig` (`backend/app/config.py`) with `RuntimeSettings`:
- `gemini_model`: `"gemini-3.5-flash-lite"` (default)
- `gemini_embedding_model`: `"models/gemini-embedding-001"`
- `embedding_provider`: `"auto"` | `"gemini"` | `"local"`
- `local_embedding_model`: `"all-MiniLM-L6-v2"`
- `chunk_size`: `1000` (bounds `200..4000`)
- `chunk_overlap`: `200` (bounds `0..1000`, clamped `< chunk_size`)
- `top_k`: `5` (bounds `1..20`)
- `similarity_threshold`: `0.35` (bounds `0.0..0.95`)

### 3.3 Vector Database (`backend/chroma_db/`)
- Uses `chromadb.PersistentClient(path=str(config.chroma_dir))`.
- Collections are scoped to the active embedding model via `get_active_collection_name()` (e.g., `finrag_gemini_models_gemini-embedding-001` or `finrag_local_all-MiniLM-L6-v2`) using `hnsw:space = "cosine"` to prevent vector dimension mismatches when switching providers.
- Cosine similarity is computed as `max(0.0, min(1.0, 1.0 - distance))`.

---

## 4. RAG & Extraction Pipeline Specifications

### 4.1 Ingestion Pipeline (`process_and_index_pdf`)
1. **Validation (`validate_pdf_bytes`):** Rejects non-`.pdf` filenames, empty files, files `> MAX_FILE_SIZE_MB` (default `50 MB`), and payloads lacking `%PDF-` magic bytes.
2. **Deduplication:** Computes SHA-256 (`compute_file_hash`); if an `indexed` record shares the hash, returns `duplicate=True` without re-indexing.
3. **Extraction (`extract_pages_from_pdf`):** Reads each page via `pypdf.PdfReader`, attempts empty-password decryption if encrypted, cleans text (`clean_financial_text`), and records 1-based `page_number`.
4. **Chunking (`chunk_extracted_pages`):** Runs `RecursiveCharacterTextSplitter` with separators `["\n\n", "\n", ". ", "; ", ", ", " ", ""]` per page so every chunk preserves exact `page_number` provenance.
5. **Embedding & Upsert:** Batches chunks (size `64`) via `embedder.embed_documents()` and upserts with deterministic IDs `{document_id}_p{page_number}_c{chunk_index}`.
6. **Metrics Parsing (`extract_financial_metrics`):** Scans lines for canonical financial row labels, infers scale (`in billions` / `in millions` / `in thousands`), maps column header years (`_find_table_header_years`) or inline years, and stores normalized USD Millions figures with snippet evidence.

### 4.2 Retrieval & Generation Pipeline (`run_rag_query`)
1. **Follow-up Condensation:** If `conversation_history` (last 8 messages) exists and Gemini is configured, `CONDENSE_QUESTION_PROMPT` rewrites the follow-up into a standalone search query (falls back to lightweight history enrichment when offline).
2. **Filtered Similarity Search:** Queries ChromaDB with optional `document_ids` `where` filter (`{"document_id": ...}` or `{"document_id": {"$in": ...}}`), keeping only chunks where `similarity >= similarity_threshold`.
3. **Insufficient Context Guard:** Returns `insufficient_context=True` immediately when `0` chunks pass the threshold or no documents are indexed.
4. **Grounded Synthesis:** Calls `ChatGoogleGenerativeAI` with `FINANCIAL_SYSTEM_PROMPT` (`temperature=0.1`, `max_retries=2`). If the configured model returns `404` / `NOT_FOUND` / `no longer available`, automatically retries once with `FALLBACK_GEMINI_MODEL` (`"gemini-3.5-flash-lite"`).

---

## 5. REST API Contract (`backend/app/routes/`)

| Method | Path | Request | Response | Status Codes |
|---|---|---|---|---|
| `GET` | `/health` | — | `HealthResponse` | `200` |
| `POST` | `/upload` | `multipart/form-data` (`file`, `document_type`) | `UploadResponse` | `201`, `400`, `500` |
| `GET` | `/documents` | — | `DocumentListResponse` | `200` |
| `DELETE` | `/documents/{document_id}` | Path `document_id` | `DeleteDocumentResponse` | `200`, `404`, `500` |
| `POST` | `/documents/reindex` | — | `{"reindexed": int, "failed": int}` | `200`, `500` |
| `POST` | `/chat` | `ChatRequest` JSON | `ChatResponse` | `200`, `502`, `500` |
| `GET` | `/chat/history` | Query `session_id` (optional) | `ChatHistoryResponse` | `200` |
| `DELETE` | `/chat/history` | Query `session_id` (optional) | `{"message": str, "cleared_turns": int}` | `200` |
| `GET` | `/analytics` | — | `AnalyticsResponse` | `200` |
| `GET` | `/settings` | — | `SettingsResponse` | `200` |
| `PUT` | `/settings` | `SettingsUpdateRequest` JSON | `SettingsResponse` | `200` |

---

## 6. Security & Reliability Controls
- **Secret Isolation:** `AppConfig.gemini_api_key` resolves keys from Streamlit session state (if active), `backend/.env` or root `.env`, `os.environ`, and `st.secrets`, ignoring placeholder values (`your_gemini_api_key_here`).
- **Git Hygiene:** `.gitignore` excludes `.env`, `backend/.env`, `backend/.env.txt`, `*.env.txt`, `.streamlit/secrets.toml`, `.venv/`, `node_modules/`, `uploads/`, and `chroma_db/` runtime artifacts.
- **Linux SQLite Compatibility:** `streamlit_app.py` swaps `sqlite3` with `pysqlite3` on Linux containers so ChromaDB meets SQLite version requirements on Streamlit Community Cloud.
