# Testing Strategy
## FinSight AI — Financial Document Intelligence (RAG Platform)

This document defines the multi-layer testing methodology used to validate PDF ingestion, vector indexing, retrieval grounding, API contracts, frontend builds, and Streamlit UI workflows.

---

## 1. Testing Objectives
- Verify that PDF validation rejects malformed or non-PDF uploads (`400 Bad Request`).
- Confirm genuine end-to-end RAG execution (PyPDF extraction → LangChain chunking → embedding generation → ChromaDB persistence → cosine retrieval → citation generation).
- Validate duplicate prevention (SHA-256) and cascading deletion across disk, JSON store, and ChromaDB.
- Ensure analytics charts reflect **only** verified metrics extracted from uploaded PDFs.
- Confirm out-of-scope queries above the similarity threshold cleanly trigger `insufficient_context=True` without fabricating data.
- Verify both the React production bundle and the 5-page Streamlit application run without runtime exceptions.

---

## 2. Test Pyramid & Scope

| Level | Tooling | Scope & Files |
|---|---|---|
| **API & RAG Integration Tests** | `pytest` + `fastapi.testclient.TestClient` | `backend/tests/test_api_and_rag.py` (`test_end_to_end_rag_workflow`) |
| **Streamlit UI & Flow Tests** | `pytest` + `streamlit.testing.v1.AppTest` | `backend/tests/test_streamlit_app.py` (`test_streamlit_multipage_navigation_and_sample_rag`) |
| **Frontend Build Verification** | Vite / Rollup (`npm run build`) | `frontend/` JSX/CSS compilation & asset bundling |
| **Live Server Smoke Tests** | Uvicorn + Streamlit HTTP probes | `GET /health` (`200 OK`), `GET /_stcore/health` (`200 ok`), `GET /` (`200`) |
| **Manual / Gemini Live UAT** | Real `GEMINI_API_KEY` + sample PDFs | End-to-end Gemini answer synthesis & follow-up reformulation |

---

## 3. Test Isolation Strategy
To prevent automated tests from mutating production `backend/uploads/`, `backend/chroma_db/`, or `backend/app/data/store.json`:
- Integration tests use `pytest`'s `tmp_path` and `monkeypatch` fixtures to isolate:
  - `config.upload_dir`, `config.chroma_dir`, and `config.settings_file`
  - `vector_store.client` (dedicated `chromadb.PersistentClient` inside `tmp_path`)
  - `PersistentStore(store_path=tmp_path / "data" / "store.json")` across route and service modules
  - `config_mod.ENV_PATH` / `ROOT_ENV_PATH` and `embedding_provider = "local"` for deterministic offline runs without external API quota dependencies.

---

## 4. Automated Test Cases

### 4.1 `test_end_to_end_rag_workflow` (`backend/tests/test_api_and_rag.py`)
1. **Health Check:** `GET /health` returns `200` and `status == "healthy"`.
2. **Input Validation:** Uploading `notes.txt` to `POST /upload` returns `400`.
3. **PDF Ingestion:** Uploading `Aurora_Cloud_2025_Annual_Report.pdf` returns `201`, `duplicate=False`, `status="indexed"`, `page_count=4`, and `chunk_count > 0`.
4. **Duplicate Detection:** Re-uploading the identical PDF returns `201` with `duplicate=True`.
5. **Document Listing:** `GET /documents` includes the indexed `document_id`.
6. **Verified Analytics:** `GET /analytics` returns `has_financial_metrics=True` and extracts `2025` revenue = `4820.0` (USD Millions).
7. **Grounded Retrieval:** `POST /chat` with a relevant revenue/liabilities query (`similarity_threshold=0.2`) returns `retrieved_count > 0` and citations matching `Aurora_Cloud_2025_Annual_Report.pdf`.
8. **Hallucination / Out-of-Scope Guard:** `POST /chat` with an unrelated query and `similarity_threshold=0.85` returns `insufficient_context=True`.
9. **Settings Persistence:** `GET /settings` and `PUT /settings` (`top_k=6`) persist and return updated values.
10. **Cascading Deletion:** `DELETE /documents/{document_id}` removes all indexed chunks (`deleted_chunks == doc["chunk_count"]`) and leaves `total == 0`.

### 4.2 `test_streamlit_multipage_navigation_and_sample_rag` (`backend/tests/test_streamlit_app.py`)
1. Boots `streamlit_app.py` via `AppTest` with isolated storage.
2. Clicks **Load Sample Financial PDFs** and verifies all `5` sample PDFs are indexed without exceptions.
3. Navigates through all 5 sidebar pages (`Document Library`, `AI Financial Assistant`, `Financial Insights`, `Settings`, `Dashboard`).
4. Triggers a sample financial question in **AI Financial Assistant** and asserts a persisted chat turn with non-empty `sources`.

---

## 5. How to Execute Tests

### Backend & Streamlit Automated Suite
```powershell
cd C:\Users\DELL\Downloads\financial-rag
$env:HF_HUB_OFFLINE="1"
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -v
```

### Frontend Production Build Check
```powershell
cd C:\Users\DELL\Downloads\financial-rag\frontend
npm run build
```

---

## 6. Observed Verification Results
- **Pytest Suite (`backend/tests`):** `2 passed` (`test_end_to_end_rag_workflow`, `test_streamlit_multipage_navigation_and_sample_rag`) in `22.60s`–`43.77s` after the latest code and sample corpus updates.
- **Frontend Build (`vite build`):** Completed with exit code `0` (`2002 modules transformed`, production assets emitted to `frontend/dist/`).
- **Live Health Checks:** Verified `uvicorn app.main:app` (`GET /health` → `200 OK`) and `streamlit run streamlit_app.py` (`GET /_stcore/health` → `200 ok`).
