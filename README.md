# FinSight AI — Financial Document Intelligence (Complete Beginner & Line-by-Line Code Guide)

Welcome! This README is written so that **even if you have zero programming knowledge**, you can understand:
1. **What this project does** and **what every technical word means** (in plain English).
2. **How the entire workflow works** step-by-step from uploading a PDF to receiving a cited answer and financial charts.
3. **Every single file and line-by-line block of code** across the backend, RAG pipeline, Streamlit Cloud app, React frontend, sample generator, and automated tests.
4. **How to run it locally and deploy it on Streamlit Cloud (`*.streamlit.app`).**

---

## Table of Contents
1. [Plain-English Overview & Beginner Glossary](#1-plain-english-overview--beginner-glossary)
2. [How the Whole System Works (Detailed Workflows)](#2-how-the-whole-system-works-detailed-workflows)
3. [Project Folder Map](#3-project-folder-map)
4. [Line-by-Line Code Walkthrough: Root & Streamlit Cloud](#4-line-by-line-code-walkthrough-root--streamlit-cloud)
5. [Line-by-Line Code Walkthrough: Backend Core, Config & Models](#5-line-by-line-code-walkthrough-backend-core-config--models)
6. [Line-by-Line Code Walkthrough: Backend Utilities (PDF & Metrics)](#6-line-by-line-code-walkthrough-backend-utilities-pdf--metrics)
7. [Line-by-Line Code Walkthrough: RAG Engine (Chunking, Embeddings, ChromaDB, Gemini)](#7-line-by-line-code-walkthrough-rag-engine-chunking-embeddings-chromadb-gemini)
8. [Line-by-Line Code Walkthrough: Backend Services & API Routes](#8-line-by-line-code-walkthrough-backend-services--api-routes)
9. [Line-by-Line Code Walkthrough: React + Tailwind Frontend](#9-line-by-line-code-walkthrough-react--tailwind-frontend)
10. [Line-by-Line Code Walkthrough: Sample Generator & Automated Tests](#10-line-by-line-code-walkthrough-sample-generator--automated-tests)
11. [How to Run Locally & Deploy on Streamlit Cloud](#11-how-to-run-locally--deploy-on-streamlit-cloud)
12. [Project Documentation (`docs/`) & Sample Questions](#12-project-documentation-docs--sample-questions)

---

## 1. Plain-English Overview & Beginner Glossary

### What Problem Does FinSight AI Solve?
Imagine you have an 80-page **Annual Report PDF** or **Balance Sheet**. If you paste questions into a normal AI chatbot without connecting your files, the AI either cannot see your document or might **guess/hallucinate** fake financial numbers.

**FinSight AI** solves this using **RAG (Retrieval-Augmented Generation)**:
- Instead of guessing from memory, the app **reads your PDF**, breaks it into small paragraphs (**chunks**), converts each paragraph into a list of numbers representing its meaning (**embeddings**), and saves them in a searchable database (**ChromaDB**).
- When you ask a question, the app finds the **most relevant paragraphs** from your PDFs and hands *only those exact paragraphs* to **Google Gemini** with strict rules: *"Answer ONLY from these excerpts, and always write the exact document name and page number."*

### Beginner Glossary (Zero Coding Background Required)
| Term | Plain-English Meaning |
|---|---|
| **Python** | The programming language running the backend server, PDF parser, AI logic, and Streamlit app. |
| **FastAPI / Uvicorn** | FastAPI is a Python framework that turns Python functions into web URLs (APIs like `/upload` or `/chat`). Uvicorn is the web server that runs FastAPI. |
| **API Endpoint** | A URL address (`POST /upload`, `POST /chat`, `GET /analytics`) that the website calls to send or receive data from Python. |
| **React + Vite + Tailwind CSS** | React builds interactive web pages out of reusable pieces (components). Tailwind CSS styles them (colors, spacing, dark navy sidebar). Vite compiles and serves React in development. |
| **Streamlit (`streamlit_app.py`)** | A Python framework that builds the entire 5-page web interface in Python alone—making it easy to host on `*.streamlit.app` without running a separate Node.js frontend. |
| **PyPDF (`pypdf`)** | A Python library that opens a PDF file and reads the text on page 1, page 2, page 3, etc. |
| **Chunking (`LangChain`)** | Splitting long PDF pages into smaller ~1,000-character pieces (with 200-character overlap so sentences aren't cut in half) so search is pinpoint accurate. |
| **Embedding** | Converting a sentence or chunk into a mathematical coordinate (a list of hundreds of decimals, called a *vector*). Sentences with similar meanings land near each other mathematically. |
| **ChromaDB** | A local **Vector Database** saved in `backend/chroma_db/` that stores chunk text, page numbers, and embedding coordinates for fast similarity search. |
| **Cosine Similarity & Threshold** | A score from `0.0` (unrelated) to `1.0` (identical meaning). Our `similarity_threshold` (default `0.35`) blocks weak matches so the AI doesn't answer off-topic questions. |
| **LLM (Google Gemini)** | The Large Language Model (`gemini-3.5-flash-lite`) that reads the retrieved PDF chunks and writes a clear, cited human answer. |
| **`.env` / `st.secrets`** | Hidden configuration files where secret passwords like `GEMINI_API_KEY` are stored safely on the server—never exposed in browser JavaScript or pushed to GitHub. |
| **JSON / Pydantic** | JSON is a simple text format (`{"key": "value"}`) used to save data and send messages over HTTP. Pydantic checks that every JSON field has the right type (number, text, list). |

---

## 2. How the Whole System Works (Detailed Workflows)

### Workflow A: Uploading & Indexing a Financial PDF
```text
User selects PDF (React UI or Streamlit UI)
   │
   ▼
1. validate_pdf_bytes()      ──► Checks .pdf extension, non-empty, <= 50 MB, starts with "%PDF-"
   │
   ▼
2. compute_file_hash()       ──► Creates a unique SHA-256 fingerprint of the file bytes.
   │                             If already indexed, stops and returns duplicate=True!
   ▼
3. extract_pages_from_pdf()  ──► PyPDF reads every page, cleans broken hyphenated words & extra spaces.
   │
   ▼
4. detect_document_category()──► Scans first 3 pages to classify (Annual Report, Balance Sheet, etc.).
   │
   ▼
5. chunk_extracted_pages()   ──► LangChain splits each page into 1000-char chunks (200-char overlap)
   │                             and tags every chunk with {document_id, document_name, page_number, chunk_index}.
   ▼
6. vector_store.add_documents()► Converts chunks to vectors (Gemini Embeddings or local MiniLM)
   │                             and saves them permanently in ChromaDB (backend/chroma_db/).
   ▼
7. extract_financial_metrics()─► Regex parser extracts verified numbers (Revenue, Net Profit, Assets,
   │                             Liabilities, Cash Flows) normalized to USD Millions + exact page number.
   ▼
8. store.upsert_document()   ──► Saves document status="indexed" & metrics to backend/app/data/store.json.
```

### Workflow B: Asking a Question in the AI Financial Assistant
```text
User types a question (e.g., "What was the revenue in 2025?") + optional Document Scope filter
   │
   ▼
1. answer_financial_question() ──► Loads recent chat history for follow-up context.
   │
   ▼
2. Query Condensation          ──► If there is prior chat history & Gemini key is set,
   │                               CONDENSE_QUESTION_PROMPT rewrites "What about 2024?" into
   │                               a standalone search query like "What was total revenue in 2024?".
   ▼
3. vector_store.similarity_search()
   │                           ──► Embeds the search query into a vector and queries ChromaDB.
   │                               Converts cosine distance to similarity = 1 - distance.
   │                               Drops any chunk below similarity_threshold (default 0.35).
   ▼
4. Grounding Gatekeepers:
   ├── 0 chunks passed threshold? ──► Returns insufficient_context=True ("Not enough info").
   ├── No GEMINI_API_KEY set?     ──► Returns matched source excerpts without calling Gemini.
   └── Chunks found + Key ready?  ──► Continues to step 5.
   │
   ▼
5. Gemini Synthesis            ──► Sends FINANCIAL_SYSTEM_PROMPT + retrieved excerpts + chat history
   │                               to Gemini (with auto-fallback to gemini-3.5-flash-lite if 404).
   ▼
6. Persist & Display           ──► Saves turn in store.json, increments total_questions_asked,
                                   and renders answer + Source References panel (page & % match).
```

### Workflow C: Financial Analytics & Charts
- Every chart on **Dashboard** and **Financial Insights** is **100% real data** extracted by `metrics_extractor.py` and aggregated by `analytics_service.py`—nothing is faked or hardcoded.
- If no PDFs with financial tables are uploaded yet, every chart displays an explicit empty state.

### Workflow D: Two Ways to Use the Same Engine
Both user interfaces call the **exact same Python services** inside `backend/app/`:
1. **Streamlit Cloud Mode (`streamlit_app.py`)**: Imports Python functions (`process_and_index_pdf`, `answer_financial_question`, `compute_analytics`) directly inside one Python process. Ideal for `*.streamlit.app`.
2. **Full-Stack Web Mode (`frontend/` + `backend/app/main.py`)**: React runs in the browser (`localhost:5173`), sends HTTP requests through Vite's `/api` proxy to FastAPI (`localhost:8000`), and FastAPI calls the exact same Python services.

---

## 3. Project Folder Map

```text
financial-rag/
├── streamlit_app.py                  # Complete 5-page Streamlit Cloud application
├── requirements.txt                  # Python packages for Streamlit Community Cloud
├── .gitignore                        # Prevents secrets (.env), .venv, node_modules from GitHub upload
├── .streamlit/
│   ├── config.toml                   # Streamlit theme (light/blue), 50 MB upload limit, CORS/XSRF
│   └── secrets.toml.example          # Template showing how to add GEMINI_API_KEY in Streamlit Cloud
├── docs/
│   ├── PRD.md                        # Product Requirements Document
│   ├── TRD.md                        # Technical Requirements Document
│   ├── IMPLEMENTATION_PLAN.md        # 6-phase build plan
│   ├── TESTING_STRATEGY.md           # Automated & manual QA strategy
│   └── DEPLOYMENT_PLAN.md            # Local & Streamlit Cloud deployment runbook
├── sample_documents/
│   ├── generate_samples.py           # Python script that builds 5 realistic financial PDFs
│   ├── Aurora_Cloud_2025_Annual_Report.pdf
│   ├── Aurora_Cloud_2025_Income_Statement.pdf
│   ├── Aurora_Cloud_2025_Balance_Sheet.pdf
│   ├── Aurora_Cloud_2025_Cash_Flow_Statement.pdf
│   └── Aurora_Cloud_Q4_2025_Equity_Research.pdf
├── backend/
│   ├── .env.example                  # Template for local environment variables
│   ├── requirements.txt              # Python packages for FastAPI backend
│   ├── chroma_db/                    # Folder where ChromaDB saves vector indexes on disk
│   ├── uploads/                      # Folder where uploaded PDFs are stored on disk
│   ├── tests/
│   │   ├── test_api_and_rag.py       # End-to-end FastAPI + RAG integration test
│   │   └── test_streamlit_app.py     # End-to-end Streamlit 5-page AppTest suite
│   └── app/
│       ├── main.py                   # FastAPI server startup, CORS, router registration
│       ├── config.py                 # Loads .env / st.secrets & persistent runtime settings
│       ├── models/schemas.py         # Pydantic data shapes for API requests/responses
│       ├── utils/
│       │   ├── logger.py             # Formatted console logger
│       │   ├── pdf_utils.py          # PDF validation, SHA-256 hash, PyPDF extraction, cleaning
│       │   └── metrics_extractor.py  # Extracts Revenue, Profit, Assets, Liabilities, Cash Flow
│       ├── rag/
│       │   ├── chunker.py            # Splits PDF pages into overlapping LangChain chunks
│       │   ├── embeddings.py         # Gemini Embeddings + local SentenceTransformer fallback
│       │   ├── vector_store.py       # ChromaDB save, cosine similarity search, and delete
│       │   └── pipeline.py           # End-to-end RAG query condensation, retrieval & LLM prompt
│       ├── services/
│       │   ├── storage.py            # Thread-safe JSON persistence (store.json)
│       │   ├── document_service.py   # Orchestrates upload, deduplication, delete & re-index
│       │   ├── chat_service.py       # Manages chat history & calls RAG pipeline
│       │   └── analytics_service.py  # Aggregates KPIs & chart series from verified metrics
│       └── routes/
│           ├── health.py             # GET /health
│           ├── documents.py          # POST /upload, GET /documents, DELETE /documents/{id}, POST /reindex
│           ├── chat.py               # POST /chat, GET /chat/history, DELETE /chat/history
│           ├── analytics.py          # GET /analytics
│           └── settings.py           # GET /settings, PUT /settings
└── frontend/
    ├── package.json                  # React, Tailwind, Lucide Icons, Recharts, Vite dependencies
    ├── vite.config.js                # Dev server port 5173 + /api -> localhost:8000 proxy
    ├── tailwind.config.js            # Custom dark navy ("navy-900") & blue ("brand-600") colors
    ├── postcss.config.js             # Enables Tailwind & Autoprefixer CSS processing
    ├── index.html                    # Single HTML shell loading Inter font and src/main.jsx
    └── src/
        ├── index.css                 # Tailwind directives & custom thin scrollbars
        ├── main.jsx                  # Mounts React <App /> into <div id="root">
        ├── App.jsx                   # App shell, top bar, Sync button, page switching
        ├── services/api.js           # Fetch wrapper calling FastAPI endpoints
        ├── utils/format.js           # Formats file sizes (KB/MB), currency ($B/$M), dates
        ├── components/
        │   ├── Sidebar.jsx           # Dark navy left menu + mobile drawer + Vector Engine status
        │   └── FinancialCharts.jsx   # 4 Recharts graphs (Revenue, Profit, Assets/Liabilities, Cash Flow)
        └── pages/
            ├── DashboardPage.jsx     # Hero banner, API key warning, 4 KPI cards, charts, recent table
            ├── DocumentLibraryPage.jsx # Drag-and-drop PDF uploader, search filter, delete button
            ├── AssistantPage.jsx     # ChatGPT-style interface + document scope + Source References panel
            ├── InsightsPage.jsx      # Executive brief button, charts, metric provenance table
            └── SettingsPage.jsx      # API key status, model/threshold/chunking form, re-index button
```

---

## 4. Line-by-Line Code Walkthrough: Root & Streamlit Cloud

### `requirements.txt` (24 lines — Cloud Dependency List)
- **Lines 1–4:** Tells Streamlit Cloud to install `streamlit>=1.50.0` (UI), `plotly>=5.24.0` (interactive charts), and `pandas>=2.2.0` (tables).
- **Lines 6–14:** Installs the RAG brain: `pypdf` (PDF reader), `chromadb` (vector database), `pysqlite3-binary; platform_system == "Linux"` (upgrades SQLite on Linux cloud servers so ChromaDB works), `langchain`, `langchain-core`, `langchain-text-splitters`, `langchain-google-genai`, and `google-genai`.
- **Lines 16–24:** Installs shared validation/utility libraries (`fastapi`, `uvicorn`, `pydantic`, `python-dotenv`, `reportlab`, `httpx`). Notice `sentence-transformers` (PyTorch) is omitted here so Streamlit Cloud builds fast and stays lightweight when using Gemini Embeddings.

### `.streamlit/config.toml` (16 lines)
- **Lines 1–7 (`[theme]`):** Sets light theme with brand blue `#2563EB`, soft slate background `#F8FAFC`, white cards `#FFFFFF`, and dark slate text `#0F172A`.
- **Lines 9–13 (`[server]`):** Runs headless (`headless = true`), raises max PDF upload size from Streamlit's default to `50` MB (`maxUploadSize = 50`), and enables CORS & XSRF security (`enableCORS = true`, `enableXsrfProtection = true`).
- **Lines 15–16 (`[browser]`):** Turns off Streamlit usage telemetry (`gatherUsageStats = false`).

### `.streamlit/secrets.toml.example` (6 lines)
- **Lines 1–6:** Template showing the exact TOML format (`GEMINI_API_KEY`, `GEMINI_MODEL = "gemini-3.5-flash-lite"`, `EMBEDDING_PROVIDER = "auto"`) to paste into Streamlit Cloud's **Settings → Secrets** box.

### `.gitignore` (29 lines)
- **Lines 1–6:** Tells Git never to upload Python virtual environments (`.venv/`, `venv/`), compiled cache (`__pycache__/`, `*.py[cod]`), or `.pytest_cache/`.
- **Lines 8–12:** Blocks secret files (`.env`, `backend/.env`, `backend/.env.txt`, `*.env.txt`, `.streamlit/secrets.toml`) from ever being uploaded to GitHub.
- **Lines 14–16:** Excludes large JavaScript build folders (`frontend/node_modules/`, `frontend/dist/`).
- **Lines 18–24:** Excludes runtime user PDFs (`backend/uploads/*`), ChromaDB files (`backend/chroma_db/*`), and local runtime JSON (`store.json`, `settings.json`), while keeping `.gitkeep` placeholder files so the empty folders still exist.
- **Lines 26–29:** Excludes OS junk files (`.DS_Store`, `Thumbs.db`).

### `streamlit_app.py` (894 lines — Complete Cloud Web Application)
- **Lines 1–10 (Linux SQLite Fix):** Imports `pysqlite3` if running on Linux (Streamlit Cloud) and swaps it into Python's `sqlite3` slot so ChromaDB never fails on older container SQLite versions.
- **Lines 12–28 (Path Auto-Detection):** Imports `pandas`, `plotly`, and `streamlit`. Checks `_candidate_backend_dirs` (`backend/`, `.`, or `financial-rag/backend/`) to locate `app/config.py` regardless of how the GitHub repo was structured.
- **Lines 29–46 (Page Config & Missing Folder Guard):** Configures wide layout and dark-navy sidebar (`st.set_page_config`). If `BACKEND_DIR` is `None`, displays a clear error explaining that `backend/app/` is missing from the repo and stops safely. Otherwise adds `BACKEND_DIR` to `sys.path` so `from app...` imports work.
- **Lines 49–68 (`_sync_streamlit_secrets`):** Copies `GEMINI_API_KEY`, `GOOGLE_API_KEY`, `GEMINI_MODEL`, `GEMINI_EMBEDDING_MODEL`, and `EMBEDDING_PROVIDER` from `st.secrets` into `os.environ` *before* importing `app.config`.
- **Lines 70–92 (Backend Imports & Sample Questions):** Imports the exact same backend services (`config`, `vector_store`, `compute_analytics`, `answer_financial_question`, `process_and_index_pdf`, `store`, etc.) and defines the 7 clickable `SAMPLE_QUESTIONS`.
- **Lines 95–206 (`_inject_custom_css`):** Injects CSS styling the sidebar dark navy (`#0B132B`), adding the gradient hero banner (`.hero-banner`), white KPI cards (`.kpi-card`), and blue-accented citation cards (`.source-card`).
- **Lines 209–246 (Helpers):** `_format_bytes` turns raw byte counts into `KB`/`MB`; `_format_millions` formats numbers like `$4.82B` or `$824.5M`; `_load_sample_pdfs` loops through `sample_documents/*.pdf` and indexes each through `process_and_index_pdf`.
- **Lines 249–382 (`_render_financial_charts`):** Builds 4 Plotly charts in a 2×2 grid (`col1..col4`):
  1. Revenue Trends (area line chart)
  2. Revenue vs. Net Profit (grouped bar chart)
  3. Assets vs. Liabilities (grouped bar chart)
  4. Cash Flow Analysis (grouped bars for Operating, Investing, Financing, and Free Cash Flow).  
  If a metric list is empty, displays an `st.info(...)` message instead of fake data.
- **Lines 385–467 (`render_dashboard`):** Draws the hero banner, shows an API key warning banner if `config.is_gemini_configured` is `False`, shows a **Load Sample Financial PDFs** quick-start button when `len(docs) == 0`, renders 4 KPI cards, renders the 4 Plotly charts, and displays the latest 10 documents in an `st.dataframe`.
- **Lines 470–559 (`render_document_library`):** Provides a category dropdown, **Load Sample PDFs** button, multi-file PDF uploader (`st.file_uploader`), **Process & Index Selected PDF(s)** button, text filter input, and a per-document card list with status badges (`🟢 Indexed`, `🔴 Failed`, `🟡 Processing`) and **Delete** buttons (`remove_document`).
- **Lines 562–678 (`render_assistant`):** Splits the screen into chat (`left_col`) and citations (`right_col`):
  - `st.multiselect` lets users restrict search to specific PDFs.
  - Shows clickable sample question buttons when the chat is empty.
  - Renders prior `store.list_chat_turns` using `st.chat_message` with **Inspect Sources →** buttons.
  - Sends new prompts (`st.chat_input` or clicked sample question) with the last 4 turns of history to `answer_financial_question`.
  - Right column renders each `SourceCitation` inside a `.source-card` showing document name, page number, `% match`, chunk number, and verbatim quote.
- **Lines 681–744 (`render_insights`):** Provides a **Generate Grounded Executive Brief** button (runs a `top_k=8` RAG summary), displays the 4 Plotly charts, and renders the full **Extracted Financial Metrics Provenance** table showing exact source document, page number, and source text line.
- **Lines 747–842 (`render_settings`):** Displays Gemini key status, lets users apply a temporary session-only password-masked `GEMINI_API_KEY`, provides a form (`st.form`) to update model, embedding provider, `similarity_threshold`, `top_k`, `chunk_size`, and `chunk_overlap`, and includes a **Re-index All Stored Documents** button.
- **Lines 845–894 (`main`):** Applies CSS, marks any stuck `"processing"` documents as `"failed"` on boot, builds the sidebar radio navigation + live status (`LLM`, `Embeddings`, `ChromaDB Chunks`), loads documents & analytics, and routes to the selected page.

---

## 5. Line-by-Line Code Walkthrough: Backend Core, Config & Models

### `backend/requirements.txt` (17 lines) & `backend/.env.example` (27 lines)
- `backend/requirements.txt` lists all Python packages needed to run FastAPI + RAG locally (`fastapi`, `uvicorn`, `pypdf`, `chromadb`, `langchain`, `langchain-google-genai`, `sentence-transformers`, `reportlab`, `pytest`, etc.).
- `backend/.env.example` documents every environment variable with safe defaults (`GEMINI_MODEL=gemini-3.5-flash-lite`, `SIMILARITY_THRESHOLD=0.35`, `MAX_FILE_SIZE_MB=50`, `CORS_ORIGINS=...`) and placeholder `GEMINI_API_KEY=your_gemini_api_key_here`.

### `backend/app/__init__.py` (1 line) & `backend/app/models/__init__.py` (1 line)
- Marker files that tell Python `app/` and `app/models/` are importable packages.

### `backend/app/config.py` (129 lines — Configuration & Secret Resolution)
- **Lines 1–16:** Imports Python helpers (`json`, `os`, `sys`, `Path`), `load_dotenv`, and `pydantic`. Resolves `BASE_DIR` (`backend/`), `ROOT_ENV_PATH` (`financial-rag/.env`), and `ENV_PATH` (`backend/.env`), loading both `.env` files if they exist (`override=False` ensures real OS environment variables take precedence).
- **Lines 19–27 (`RuntimeSettings`):** A Pydantic model enforcing safe ranges on runtime settings: `gemini_model` (`"gemini-3.5-flash-lite"`), `gemini_embedding_model` (`"models/gemini-embedding-001"`), `embedding_provider` (`"auto"`, `"gemini"`, or `"local"`), `local_embedding_model` (`"all-MiniLM-L6-v2"`), `chunk_size` (`200–4000`), `chunk_overlap` (`0–1000`), `top_k` (`1–20`), and `similarity_threshold` (`0.0–0.95`).
- **Lines 30–57 (`AppConfig.__init__` & `_resolve_dir`):** Creates `backend/uploads/`, `backend/chroma_db/`, and `backend/app/data/` directories automatically on startup, reads `MAX_FILE_SIZE_MB`, `HOST`, `PORT`, `CORS_ORIGINS`, and loads persisted `RuntimeSettings`.
- **Lines 59–88 (`gemini_api_key` & `is_gemini_configured`):** Dynamically reloads `.env` files and searches in priority order: Streamlit session key (if running inside Streamlit), `GEMINI_API_KEY` env var, `GOOGLE_API_KEY` env var, and `st.secrets`. Strips quotes/whitespace and rejects `"your_gemini_api_key_here"`. `is_gemini_configured` returns `True` only when a real key is found.
- **Lines 90–96 (`resolved_embedding_provider`):** Returns `"gemini"` if provider is `"auto"` or `"gemini"` *and* an API key is configured; otherwise safely falls back to `"local"`.
- **Lines 98–126 (`_load_runtime_settings` & `update_runtime_settings`):** Loads defaults from env vars, overlays any saved `backend/app/data/settings.json`, ensures `chunk_overlap` is always smaller than `chunk_size`, and writes updates back to `settings.json`.
- **Line 129:** Instantiates the shared `config = AppConfig()` singleton used everywhere in the app.

### `backend/app/main.py` (62 lines — FastAPI Server Entrypoint)
- **Lines 1–10:** Imports FastAPI, CORS middleware, `config`, all 5 route modules, `store`, and `logger`.
- **Lines 13–28 (`lifespan`):** Runs once when FastAPI boots: scans `store.list_documents()` and marks any leftover `"processing"` document (from a crash/interrupt) as `"failed"`, logs Gemini/embedding/ChromaDB startup status, then yields control until shutdown.
- **Lines 31–47 (`app` & `CORSMiddleware`):** Creates the FastAPI instance (auto-generating `/docs` Swagger UI) and permits browser requests from `config.cors_origins` (e.g., React on `localhost:5173`).
- **Lines 49–53:** Attaches all routers (`health`, `documents`, `chat`, `analytics`, `settings`).
- **Lines 56–62 (`/`):** Root endpoint returning API name and links to `/docs` and `/health`.

### `backend/app/models/schemas.py` (174 lines — Data Contracts)
Defines every Pydantic schema so invalid data is caught immediately and API JSON responses stay strongly typed:
- **Lines 5–14 (`ExtractedMetric`):** Holds one verified financial metric (`metric_key`, `metric_label`, `period`, `value`, `unit`, `document_id`, `document_name`, `page_number`, `evidence_snippet`).
- **Lines 17–39 (`DocumentRecord`, `UploadResponse`, `DocumentListResponse`, `DeleteDocumentResponse`):** Shapes for document metadata, upload status (`duplicate` flag), document list, and deletion count (`deleted_chunks`).
- **Lines 42–87 (`ChatMessageItem`, `SourceCitation`, `ChatRequest`, `ChatResponse`, `StoredChatTurn`, `ChatHistoryResponse`):** Shapes for chat turns, citation cards (`similarity_score`, `page_number`, `excerpt`), request validation (`question` length `1–4000`), and `insufficient_context` flag.
- **Lines 90–137 (`ProcessingStatusSummary`, `RevenueProfitPoint`, `AssetsLiabilitiesPoint`, `CashFlowPoint`, `AnalyticsResponse`):** Chart-ready time-series structures with `source_documents` lists attached to each period.
- **Lines 140–174 (`SettingsResponse`, `SettingsUpdateRequest`, `HealthResponse`):** Shapes for configuration endpoints and `/health` telemetry.

---

## 6. Line-by-Line Code Walkthrough: Backend Utilities (PDF & Metrics)

### `backend/app/utils/__init__.py` (1 line) & `backend/app/utils/logger.py` (17 lines)
- `logger.py` (`get_logger`): Creates a standard `stdout` logger formatted as `YYYY-MM-DD HH:MM:SS | LEVEL | module | message` without duplicating handlers across imports.

### `backend/app/utils/pdf_utils.py` (102 lines — PDF Validation & Text Extraction)
- **Lines 1–14 (`ExtractedPage`):** Imports `hashlib`, `re`, and `pypdf.PdfReader`, and defines a simple `ExtractedPage(page_number, text)` dataclass.
- **Lines 17–18 (`compute_file_hash`):** Returns the SHA-256 hexadecimal digest of raw PDF bytes for exact duplicate detection.
- **Lines 21–30 (`validate_pdf_bytes`):** Enforces 4 security/integrity checks: filename must end in `.pdf`, file cannot be 0 bytes, size cannot exceed `max_size_mb`, and the first 1 KB must start with `%PDF-` (prevents renamed `.exe`/`.txt` files).
- **Lines 33–47 (`clean_financial_text`):** Strips null bytes (`\x00`), rejoins English words split across line breaks (`re-` + `\n` + `venue` → `revenue` without breaking negative numbers), trims extra spaces per line, and collapses 3+ blank lines into 2.
- **Lines 50–74 (`extract_pages_from_pdf`):** Opens the PDF with `PdfReader`, tries empty-password decryption if marked encrypted, extracts text page-by-page (`start=1`), cleans each page, skips empty pages, and raises a clear error if zero extractable text exists (e.g., image-only scanned PDFs).
- **Lines 77–102 (`detect_document_category`):** Combines filename + first 3 pages of text and checks financial keywords to classify into `Annual Report`, `Balance Sheet`, `Income Statement`, `Cash Flow Statement`, `Financial Research Report`, or `Financial Report`.

### `backend/app/utils/metrics_extractor.py` (259 lines — Quantitative Financial Parser)
- **Lines 1–79 (`METRIC_PATTERNS`):** Maps 8 canonical metrics (`revenue`, `net_profit`, `total_assets`, `total_liabilities`, `operating_cash_flow`, `investing_cash_flow`, `financing_cash_flow`, `free_cash_flow`) to regex label patterns.
- **Lines 81–86 (`YEAR_RE`, `NUM_RE`):** `YEAR_RE` matches fiscal years `2010–2039` (with optional `FY`). `NUM_RE` parses currencies, commas, decimals, negative parentheses like `(640.0)`, and `B`/`M`/`K`/`billion`/`million`/`thousand` suffixes.
- **Lines 89–98 (`_detect_page_scale`):** Checks page text for `"in billions"` (`×1000`), `"in millions"` (`×1`), or `"in thousands"` (`×0.001`) so every extracted figure is normalized to **USD Millions**.
- **Lines 101–131 (`_parse_numeric_token`):** Converts a regex number match to a float, skips bare 4-digit years like `2024` so years aren't mistaken for dollar amounts, applies scale suffixes, and handles `-` or `(...)` negatives.
- **Lines 134–148 (`_find_table_header_years`):** Scans up to 8 lines above a financial row to locate column-header years (e.g., `["2025", "2024", "2023"]`).
- **Lines 151–259 (`extract_financial_metrics`):** Iterates through every page and line:
  - Skips footnote lines (`note ...`).
  - Matches canonical metric labels while filtering out false positives (`revenue growth`, `revenue per share`, `return on total assets`).
  - Parses numeric values on the line, maps them to inline years or table column header years, deduplicates `(metric_key, period)`, and stores `ExtractedMetric` records with `page_number` and `evidence_snippet`.

---

## 7. Line-by-Line Code Walkthrough: RAG Engine (Chunking, Embeddings, ChromaDB, Gemini)

### `backend/app/rag/__init__.py` (1 line)
- Package marker for `app.rag`.

### `backend/app/rag/chunker.py` (58 lines — Text Splitting)
- **Lines 1–10:** Imports LangChain `Document` and `RecursiveCharacterTextSplitter`.
- **Lines 11–58 (`chunk_extracted_pages`):** Initializes `RecursiveCharacterTextSplitter` with `chunk_size` (default `1000`), `chunk_overlap` (default `200`), and hierarchy `["\n\n", "\n", ". ", "; ", ", ", " ", ""]` so splits prefer paragraph/sentence boundaries. Loops through each `ExtractedPage` and creates `Document` objects carrying full provenance metadata (`document_id`, `document_name`, `document_type`, `file_hash`, `page_number`, `chunk_index`).

### `backend/app/rag/embeddings.py` (70 lines — Dual Embedding Provider)
- **Lines 12–28 (`LocalSentenceTransformerEmbeddings`):** LangChain `Embeddings` subclass wrapping HuggingFace `SentenceTransformer` with `normalize_embeddings=True` for local/offline cosine search.
- **Lines 30–46 (`_load_sentence_transformer`):** Cached (`@lru_cache`) lazy loader that tries `local_files_only=True` first (fast offline startup) and falls back to downloading if not cached, raising an instructive error if `sentence-transformers` is not installed (e.g., lightweight cloud containers).
- **Lines 48–56 (`get_active_collection_name`):** Builds a sanitized ChromaDB collection name tied to the active provider & model (e.g., `finrag_gemini_models_gemini-embedding-001` vs. `finrag_local_all-MiniLM-L6-v2`) so switching embedding dimensions never corrupts a collection.
- **Lines 59–70 (`get_embedding_model`):** Returns `GoogleGenerativeAIEmbeddings` when Gemini is active, or `LocalSentenceTransformerEmbeddings` otherwise.

### `backend/app/rag/vector_store.py` (132 lines — Persistent ChromaDB Client)
- **Lines 1–17 (`ChromaVectorStore.__init__` & `_get_collection`):** Creates a `chromadb.PersistentClient` pointing at `backend/chroma_db/` and gets/creates collections configured with `{"hnsw:space": "cosine"}`.
- **Lines 23–57 (`add_documents`):** Extracts texts, metadatas, and deterministic IDs (`{doc_id}_p{page}_c{chunk}`). Processes chunks in batches of `64` through `embedder.embed_documents()` and `collection.upsert(...)` to handle large multi-hundred-page PDFs reliably.
- **Lines 59–106 (`similarity_search`):** Embeds the user query, builds a Chroma `where` filter if `document_ids` were selected, queries top `min(top_k, count)` results, converts Chroma cosine distance to similarity (`1.0 - distance`), filters out results below `similarity_threshold`, and sorts highest-score first.
- **Lines 108–123 (`delete_document`):** Removes all vector chunks matching `document_id` across the target collection (or all collections).
- **Lines 125–132 (`count_chunks` & singleton):** Counts vectors in the active collection and exposes `vector_store = ChromaVectorStore()`.

### `backend/app/rag/pipeline.py` (258 lines — Core RAG Chain & Anti-Hallucination Logic)
- **Lines 16–28 (`FINANCIAL_SYSTEM_PROMPT`):** Strict prompt instructing Gemini to answer **only** from `{context}`, cite `[Document Name, Page X]` after every claim, never fabricate figures, and state *"The uploaded financial documents do not contain sufficient information to answer this fully."* when evidence is missing.
- **Lines 30–49 (`CONDENSE_QUESTION_PROMPT` & `ANSWER_PROMPT`):** LangChain `ChatPromptTemplate` objects supporting `MessagesPlaceholder("chat_history")` for multi-turn conversations.
- **Lines 52–102 (`RAGResult`, `_build_langchain_history`, `_format_context`, `_to_citations`):** Converts the last 8 chat messages to LangChain `HumanMessage`/`AIMessage`, formats numbered excerpts with source/page/relevance headers for the LLM, and builds 420-char `SourceCitation` cards for the UI.
- **Lines 105–114 (`FALLBACK_GEMINI_MODEL` & `_get_gemini_llm`):** Sets `FALLBACK_GEMINI_MODEL = "gemini-3.5-flash-lite"` and constructs `ChatGoogleGenerativeAI` with low `temperature=0.1` (factual consistency) and `max_retries=2`.
- **Lines 117–258 (`run_rag_query`):** Orchestrates the 6-step query pipeline:
  1. Checks `has_indexed_documents` (lines 133–146).
  2. Rewrites follow-up questions with conversation history when available (lines 149–168).
  3. Queries `vector_store.similarity_search` (lines 171–176).
  4. Returns `insufficient_context=True` if no chunks pass `similarity_threshold` (lines 180–194).
  5. Returns matched source citations without synthesis if `GEMINI_API_KEY` is missing (lines 196–211).
  6. Invokes `(ANSWER_PROMPT | llm | StrOutputParser())` with automatic retry using `gemini-3.5-flash-lite` if an older configured model throws `404 NOT_FOUND` (lines 221–240), then detects insufficient-context markers in the answer (lines 242–258).

---

## 8. Line-by-Line Code Walkthrough: Backend Services & API Routes

### Services (`backend/app/services/`)
- **`__init__.py` (1 line):** Package marker.
- **`storage.py` (125 lines — `PersistentStore`):**
  - Lines 1–28: Initializes `backend/app/data/store.json` with a `threading.Lock` so simultaneous requests never corrupt JSON.
  - Lines 30–67: `list_documents`, `get_document`, `find_by_hash` (checks indexed documents by SHA-256), `upsert_document`, and `delete_document`.
  - Lines 69–125: `replace_document_metrics`, `list_metrics`, `append_chat_turn` (caps stored history at the 200 most recent turns and increments `total_questions_asked`), `list_chat_turns`, `clear_chat_turns`, and `get_total_questions_asked`.
- **`document_service.py` (179 lines):**
  - Lines 20–23 (`_sanitize_filename`): Strips unsafe characters from uploaded filenames before saving to disk.
  - Lines 26–113 (`process_and_index_pdf`): Runs the full ingestion pipeline (`validate_pdf_bytes` → `compute_file_hash` → duplicate check → write PDF to `uploads/` → `extract_pages_from_pdf` → `detect_document_category` → `chunk_extracted_pages` → `vector_store.add_documents` → `extract_financial_metrics` → `store.upsert_document`). On failure, marks status `"failed"` and deletes partial disk files.
  - Lines 116–138 (`list_all_documents` & `remove_document`): Lists documents and performs cascading deletion across ChromaDB vectors, uploaded PDF files, and `store.json`.
  - Lines 141–179 (`reindex_all_documents`): Re-reads saved PDFs in `uploads/` and re-indexes them into the currently active embedding collection (used when switching between `local` and `gemini` embeddings or changing `chunk_size`).
- **`chat_service.py` (53 lines — `answer_financial_question`):**
  - Loads indexed documents; if client didn't send `conversation_history`, hydrates up to 6 prior turns for that `session_id`; invokes `run_rag_query(...)`; saves the new `StoredChatTurn` in `store`; returns `ChatResponse`.
- **`analytics_service.py` (96 lines — `compute_analytics`):**
  - Aggregates document counts, status breakdown (`indexed`, `processing`, `failed`), total chunks, and `total_questions_asked`.
  - Groups verified `ExtractedMetric` rows by `period` and emits `revenue_trends`, `net_profit_comparison`, `assets_vs_liabilities`, `cash_flow_analysis`, and `has_financial_metrics`.

### API Routes (`backend/app/routes/`)
- **`__init__.py` (1 line):** Package marker.
- **`health.py` (32 lines):** `GET /health` returns service status, `gemini_configured`, active embedding provider/collection, chunk count, and model/threshold details.
- **`documents.py` (68 lines):**
  - `POST /upload` (reads multipart `UploadFile` + `document_type`, returns `201` or `400` on invalid PDF).
  - `GET /documents` (returns all `DocumentRecord` items).
  - `DELETE /documents/{document_id}` (returns `404` if missing, else `200`).
  - `POST /documents/reindex` (triggers `reindex_all_documents`).
- **`chat.py` (36 lines):** `POST /chat` (returns `502` if upstream Gemini call fails), `GET /chat/history`, and `DELETE /chat/history`.
- **`analytics.py` (11 lines):** `GET /analytics` calls `compute_analytics()`.
- **`settings.py` (32 lines):** `GET /settings` and `PUT /settings` view and persist `RuntimeSettings`.

---

## 9. Line-by-Line Code Walkthrough: React + Tailwind Frontend

### Build & Styling Config (`frontend/`)
- **`package.json` (24 lines):** Declares runtime libraries (`react`, `react-dom`, `lucide-react`, `recharts`) and dev build tools (`vite`, `@vitejs/plugin-react`, `tailwindcss`, `postcss`, `autoprefixer`), plus `dev`/`build`/`preview` scripts.
- **`vite.config.js` (16 lines):** Starts dev server on port `5173` and forwards any `/api/*` browser call to `http://127.0.0.1:8000/*` (rewriting `/api` off the path so `fetch("/api/health")` hits FastAPI `GET /health`).
- **`tailwind.config.js` (36 lines):** Adds custom `navy` (`950` to `600`) and `brand` (`50` to `700`) colors plus the `Inter` font family.
- **`postcss.config.js` (6 lines) & `index.html` (18 lines):** Wires Tailwind into Vite, loads Google Fonts (`Inter`), and mounts `<div id="root"></div>` via `src/main.jsx`.
- **`src/index.css` (32 lines) & `src/main.jsx` (10 lines):** Loads `@tailwind` layers, defines `.tabular-nums` (keeps financial columns aligned), styles thin scrollbars, and renders `<App />` inside `<React.StrictMode>`.

### Core Frontend Logic & Shared Components (`frontend/src/`)
- **`src/services/api.js` (75 lines):**
  - Lines 1–18 (`request`): Wraps browser `fetch` against `VITE_API_BASE_URL || "/api"`, parses JSON/text, and adds an explicit error message when Vite's proxy returns an empty `500` because FastAPI on port `8000` is stopped.
  - Lines 20–75 (`api`): Exposes typed helper methods for every backend route (`getHealth`, `getDocuments`, `uploadDocument`, `deleteDocument`, `reindexDocuments`, `askQuestion`, `getChatHistory`, `clearChatHistory`, `getAnalytics`, `getSettings`, `updateSettings`).
- **`src/utils/format.js` (32 lines):** `formatBytes` (`B`/`KB`/`MB`/`GB`), `formatCurrencyMillions` (`$1.20B` or `$824.5M`), and `formatDateTime` (locale timestamp).
- **`src/App.jsx` (129 lines):**
  - Holds global state (`activePage`, `mobileOpen`, `health`, `documents`, `analytics`, `refreshing`, `backendError`).
  - `refreshAll()` fetches `/health`, `/documents`, and `/analytics` in parallel on initial load and whenever documents/chats/settings change.
  - Renders `<Sidebar />`, sticky top header with **Sync** button, connection error banner if backend is offline, and whichever of the 5 pages matches `activePage`.
- **`src/components/Sidebar.jsx` (145 lines):** Renders the dark navy (`bg-navy-900`) navigation menu for the 5 pages, a live **Vector Engine** status card (`Online`/`Checking`, `LLM`, `Embeddings`, `Chroma Chunks`), and a slide-over mobile drawer.
- **`src/components/FinancialCharts.jsx` (259 lines):**
  - `ChartEmptyState` (lines 16–27): Shown whenever a chart has no document-verified rows yet.
  - `CustomTooltip` (lines 29–54): Shows period values formatted as currency plus exact `source_documents` (`file.pdf (p.2)`).
  - `FinancialCharts` (lines 56–259): Uses Recharts `ResponsiveContainer` to draw 4 charts: `AreaChart` (Revenue Trends) and 3 `BarChart`s (Revenue vs. Net Profit, Assets vs. Liabilities, Cash Flow Analysis).

### Frontend Pages (`frontend/src/pages/`)
- **`DashboardPage.jsx` (232 lines):** Hero banner with quick buttons (**Upload PDF**, **Ask AI Assistant**), amber warning banner if `GEMINI_API_KEY` is missing, 4 KPI cards, `<FinancialCharts />`, and a 5-row Recent Document Activity table.
- **`DocumentLibraryPage.jsx` (325 lines):** Document category selector (`DOC_TYPES`), drag-and-drop PDF dropzone (`onDrop`, `onDragOver`), multi-file upload loop calling `api.uploadDocument`, live loading spinner, search input filter, full document metadata table, and per-row **Delete** button.
- **`AssistantPage.jsx` (448 lines):**
  - Hydrates persisted chat history on mount (`api.getChatHistory("default")`).
  - Document scope filter strip (`selectedDocIds`) so users can target specific PDFs.
  - Sample question starter grid (`SAMPLE_QUESTIONS`) when empty.
  - Message thread with user/assistant bubbles, inline citation pills (`document_name (p.X)`), **Copy** button, auto-scroll (`endRef`), and `Enter`-to-send textarea.
  - Right-hand **Source References** panel showing clicked/latest assistant turn citations with similarity badge (`% match`) and verbatim chunk excerpt.
- **`InsightsPage.jsx` (162 lines):** **Generate Grounded Executive Brief** button (calls `/chat` with `top_k: 8`), displays synthesized brief + citation pills, embeds `<FinancialCharts />`, and renders the **Extracted Financial Metrics Provenance** table.
- **`SettingsPage.jsx` (283 lines):** Fetches `/settings` on load, displays backend `GEMINI_API_KEY` security status, lets users edit Gemini model, embedding provider, `similarity_threshold` slider (`0.0–0.90`), `top_k`, `chunk_size`, and `chunk_overlap`, save via `PUT /settings`, or run **Re-index All Documents**.

---

## 10. Line-by-Line Code Walkthrough: Sample Generator & Automated Tests

- **`sample_documents/generate_samples.py` (329 lines):** Uses `reportlab` (`SimpleDocTemplate`, `Table`, `Paragraph`, `PageBreak`) to generate 5 realistic financial PDFs for *Aurora Cloud Technologies Inc.* (`Annual Report`, `Income Statement`, `Balance Sheet`, `Cash Flow Statement`, `Q4 Equity Research`).
- **`backend/tests/test_api_and_rag.py` (143 lines):**
  - Lines 26–50: Uses `pytest` `tmp_path` and `monkeypatch` to isolate uploads, ChromaDB, and `store.json` from real user data.
  - Lines 52–143: Tests all 10 end-to-end API steps (`GET /health`, invalid `.txt` `400` rejection, PDF upload & indexing, duplicate detection, `/documents`, `/analytics` verifying `2025` revenue `4820.0`, `/chat` retrieval with citations, out-of-scope query returning `insufficient_context=True`, `GET`/`PUT /settings`, and cascading `DELETE /documents/{id}`).
- **`backend/tests/test_streamlit_app.py` (75 lines):**
  - Lines 23–48: Boots `streamlit_app.py` in isolated `AppTest`.
  - Lines 50–75: Clicks **Load Sample Financial PDFs** (verifies all 5 sample PDFs index cleanly), navigates across all 5 sidebar pages without errors, clicks a sample question in **AI Financial Assistant**, and verifies a grounded turn with source citations is saved.

---

## 11. How to Run Locally & Deploy on Streamlit Cloud

### Option A: Streamlit Community Cloud (`*.streamlit.app`)
1. Push this repository to GitHub (already synced at `NageswararaoKakaraparthi/finsight-ai---financial-document-intelligence`, branch `main`).
2. Open [share.streamlit.io](https://share.streamlit.io/) → **Create app** → select your repository, branch `main`, and Main file path `streamlit_app.py`.
3. Under **Advanced settings → Secrets**, paste:
   ```toml
   GEMINI_API_KEY = "your_active_gemini_api_key"
   GEMINI_MODEL = "gemini-3.5-flash-lite"
   ```
4. Click **Deploy**!

To run the Streamlit UI locally from `financial-rag/`:
```powershell
.\backend\.venv\Scripts\streamlit.exe run streamlit_app.py
```

### Option B: Full-Stack Local Mode (FastAPI + React)
1. **Configure API key** in `financial-rag/backend/.env`:
   ```powershell
   cd C:\Users\DELL\Downloads\financial-rag\backend
   Copy-Item .env.example .env
   # Set GEMINI_API_KEY=your_active_gemini_api_key inside .env
   ```
2. **Terminal 1 — Start FastAPI Backend:**
   ```powershell
   cd C:\Users\DELL\Downloads\financial-rag\backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
3. **Terminal 2 — Start React Frontend:**
   ```powershell
   cd C:\Users\DELL\Downloads\financial-rag\frontend
   npm install
   npm run dev
   ```
4. Open **http://localhost:5173** in your browser (Swagger API docs: **http://localhost:8000/docs**).

### Run Automated Tests
```powershell
cd C:\Users\DELL\Downloads\financial-rag
$env:HF_HUB_OFFLINE="1"
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -v
```

---

## 12. Project Documentation (`docs/`) & Sample Questions

Additional engineering artifacts are included in [`docs/`](./docs):
- [`docs/PRD.md`](./docs/PRD.md) — Product Requirements Document
- [`docs/TRD.md`](./docs/TRD.md) — Technical Requirements Document
- [`docs/IMPLEMENTATION_PLAN.md`](./docs/IMPLEMENTATION_PLAN.md) — Phased Build Plan
- [`docs/TESTING_STRATEGY.md`](./docs/TESTING_STRATEGY.md) — QA & Test Isolation Strategy
- [`docs/DEPLOYMENT_PLAN.md`](./docs/DEPLOYMENT_PLAN.md) — Cloud & Local Deployment Runbook

**Try These Questions After Loading `sample_documents/`:**
- *What was the company's total revenue in 2025?*
- *Compare revenue and net profit across two financial years.*
- *What are the company's major liabilities?*
- *Explain the company's cash flow position.*
- *What was the year-over-year revenue growth?*
- *Summarize the management discussion section.*
- *Identify the major financial risks mentioned in the report.*
