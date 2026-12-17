# Deployment Plan
## FinSight AI — Financial Document Intelligence (RAG Platform)

This document outlines environment configuration, security prerequisites, local execution procedures, and cloud deployment steps for **Streamlit Community Cloud (`*.streamlit.app`)** and **Full-Stack React + FastAPI** hosting.

---

## 1. Environment Variables & Secrets Management

| Variable | Default | Required For | Description |
|---|---|---|---|
| `GEMINI_API_KEY` | — | Gemini LLM & Embeddings | Google Gemini API key (also accepts `GOOGLE_API_KEY`) |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | LLM Generation | Primary Gemini chat model |
| `GEMINI_EMBEDDING_MODEL` | `models/gemini-embedding-001` | Gemini Embeddings | Vector embedding model when Gemini key is active |
| `EMBEDDING_PROVIDER` | `auto` | Vector Store | `auto` (Gemini if key set, else local), `gemini`, or `local` |
| `LOCAL_EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Offline Embeddings | Local SentenceTransformer fallback model |
| `CHUNK_SIZE` | `1000` | Text Splitting | Characters per chunk (`200–4000`) |
| `CHUNK_OVERLAP` | `200` | Text Splitting | Overlap between adjacent chunks (`0–1000`) |
| `TOP_K` | `5` | Retrieval | Max chunks passed to LLM (`1–20`) |
| `SIMILARITY_THRESHOLD` | `0.35` | Retrieval | Minimum cosine similarity score (`0.0–0.95`) |
| `MAX_FILE_SIZE_MB` | `50` | Upload Guard | Maximum PDF upload size |
| `CORS_ORIGINS` | `http://localhost:5173,...` | FastAPI CORS | Comma-separated allowed frontend origins |

### Security Checklist Before Deployment
- Never commit `.env`, `backend/.env`, `*.env.txt`, or `.streamlit/secrets.toml` to Git (enforced by `.gitignore`).
- Keep only placeholder values (`your_gemini_api_key_here`) in `backend/.env.example` and `.streamlit/secrets.toml.example`.
- Rotate any API key immediately if it was ever pasted into a tracked file.

---

## 2. Deployment Option A: Streamlit Community Cloud (`*.streamlit.app`)

### 2.1 Prerequisites
- Clean GitHub repository containing `streamlit_app.py`, `requirements.txt`, `.streamlit/config.toml`, `sample_documents/`, and `backend/app/` (already pushed to `NageswararaoKakaraparthi/finsight-ai---financial-document-intelligence`, branch `main`).
- A valid Google Gemini API key.

### 2.2 Deployment Steps
1. Sign in to [share.streamlit.io](https://share.streamlit.io/) with GitHub.
2. Click **Create app** and select:
   - **Repository:** `NageswararaoKakaraparthi/finsight-ai---financial-document-intelligence`
   - **Branch:** `main`
   - **Main file path:** `streamlit_app.py`
3. Open **Advanced settings → Secrets** and configure:
   ```toml
   GEMINI_API_KEY = "your_active_gemini_api_key"
   GEMINI_MODEL = "gemini-3.5-flash-lite"
   EMBEDDING_PROVIDER = "auto"
   ```
4. Click **Deploy** (or **Manage app → Reboot app** after pushing updates).

### 2.3 Post-Deploy Smoke Test
1. Confirm the app renders without `ModuleNotFoundError` and sidebar shows `LLM (Gemini): Connected` and `Embeddings: gemini`.
2. Click **Load Sample Financial PDFs** on the **Dashboard** to verify PyPDF + ChromaDB indexing and Plotly chart rendering.
3. Ask `"What was the company's total revenue in 2025?"` in **AI Financial Assistant** and verify inline citations + the **Source References Panel**.

### 2.4 Cloud Operational Note
Streamlit Community Cloud uses ephemeral container storage on reboot/sleep. Uploaded PDFs and ChromaDB vectors persist across active sessions, and users can re-index the bundled `sample_documents/` in one click after a container restart.

---

## 3. Deployment Option B: Local Full-Stack (FastAPI + React)

### 3.1 Backend Setup & Run
```powershell
cd C:\Users\DELL\Downloads\financial-rag\backend
Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY=your_active_gemini_api_key
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Verify backend health at `http://localhost:8000/health` and Swagger docs at `http://localhost:8000/docs`.

### 3.2 Frontend Setup & Run
In a second terminal:
```powershell
cd C:\Users\DELL\Downloads\financial-rag\frontend
npm install
npm run dev
```
Open `http://localhost:5173`. (Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.)

### 3.3 Production Hosting (Separate Frontend & Backend)
- **Backend (Render / Railway / Cloud Run / Docker):** Serve `uvicorn app.main:app --host 0.0.0.0 --port $PORT` with persistent volume mounts for `backend/uploads/`, `backend/chroma_db/`, and `backend/app/data/`, and set `CORS_ORIGINS` to your production frontend URL.
- **Frontend (Vercel / Netlify / Cloudflare Pages):** Build `frontend/` with `npm run build` (`dist/`) and set `VITE_API_BASE_URL` to your deployed FastAPI base URL.

---

## 4. Rollback & Troubleshooting Playbook
- **404 Model Not Found (`gemini-2.5-flash`):** Update `GEMINI_MODEL=gemini-3.5-flash-lite` in `.env` / Secrets; `pipeline.py` also falls back automatically on `404`.
- **Vite Proxy `500` Error on Localhost:** Ensure FastAPI (`uvicorn`) is running on port `8000` in a separate terminal.
- **Switching Embedding Provider (`local` ↔ `gemini`):** Click **Re-index All Documents** in **Settings** so previously uploaded PDFs are indexed into the active embedding collection.
- **GitHub Push Protection (`GH013`):** Never place real keys in `*.example` files; keep keys only in gitignored `.env` or Streamlit Secrets.
