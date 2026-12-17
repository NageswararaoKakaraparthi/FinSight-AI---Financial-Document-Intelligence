# Product Requirements Document (PRD)
## FinSight AI — Financial Document Intelligence (RAG Platform)

**Document Version:** 1.0  
**Project Type:** AI-Powered Financial Document Intelligence & Retrieval-Augmented Generation (RAG) Web Platform  
**Target Deployment:** Local Full-Stack (React + FastAPI) & Streamlit Community Cloud (`*.streamlit.app`)

---

## 1. Executive Summary & Problem Statement

### 1.1 Problem Statement
Financial analysts, auditors, students, and decision-makers regularly analyze multi-page financial PDFs—including annual reports, balance sheets, income statements, cash flow statements, and equity research reports. Extracting exact figures, comparing multi-year trends, and identifying risk disclosures manually is slow and error-prone. Conversely, standard ungrounded LLMs often hallucinate numbers or cite nonexistent sources.

### 1.2 Product Vision
**FinSight AI** is a context-grounded Financial Document Intelligence platform powered by Retrieval-Augmented Generation (RAG). Users upload financial PDFs, which are automatically parsed, chunked, embedded into a persistent vector database (ChromaDB), and queried via an interactive AI assistant that strictly grounds answers in retrieved passages with inline document names and page-number citations.

---

## 2. Product Objectives & Success Criteria

| Objective | Success Criteria |
|---|---|
| **Accurate Document Ingestion** | Validate, deduplicate (SHA-256), extract clean page-by-page text via PyPDF, and index chunks into ChromaDB automatically. |
| **Zero-Hallucination Grounded Q&A** | Every answer is synthesized strictly from retrieved chunks above a configurable `similarity_threshold`, displaying `[Document Name, Page X]` citations and refusing to fabricate missing figures. |
| **Multi-Turn Financial Analysis** | Maintain conversation history and reformulate follow-up questions for accurate retrieval across turns. |
| **Verified Financial Analytics** | Render KPI cards and charts exclusively from quantitative metrics extracted and traced to exact PDF pages—never hardcoded or synthetic figures. |
| **Accessible Deployment** | Support both a modern React + FastAPI SaaS architecture and a single-click Streamlit Cloud (`*.streamlit.app`) deployment. |

---

## 3. Target Users & Personas

1. **Financial / Equity Analyst:** Queries annual reports and research notes for revenue growth, margins, liabilities, and risk factors with verifiable page citations.
2. **Audit & Compliance Reviewer:** Inspects verbatim source excerpts and similarity scores in the Source References panel to verify financial claims.
3. **Academic / ML Project Evaluator:** Reviews end-to-end RAG ingestion, vector retrieval, anti-hallucination guardrails, and full-stack integration.

---

## 4. Functional Requirements

### 4.1 Document Management (`Document Library`)
- **FR-1.1:** Support uploading single or multiple `.pdf` files up to `50 MB` per file.
- **FR-1.2:** Validate file extension (`.pdf`), `%PDF-` header signature, non-empty content, and decrypt unpassworded encrypted PDFs where possible.
- **FR-1.3:** Prevent duplicate indexing using SHA-256 file hashes.
- **FR-1.4:** Auto-detect or allow manual selection of document category (`Annual Report`, `Balance Sheet`, `Income Statement`, `Cash Flow Statement`, `Financial Research Report`).
- **FR-1.5:** Display filename, document ID, category, size, page count, indexed chunk count, extracted metrics count, status (`processing`, `indexed`, `failed`), and upload timestamp.
- **FR-1.6:** Support deleting a document and cascading removal across the uploaded PDF file, ChromaDB vectors, and extracted metrics.
- **FR-1.7:** Provide sample financial PDFs (`sample_documents/`) for immediate testing.

### 4.2 RAG Processing & Chatbot (`AI Financial Assistant`)
- **FR-2.1:** Extract text per page with line-wrap hyphenation cleanup while preserving currency values and table rows.
- **FR-2.2:** Split text into overlapping chunks (`chunk_size=1000`, `chunk_overlap=200` defaults) with `document_id`, `document_name`, `page_number`, and `chunk_index` metadata.
- **FR-2.3:** Support optional document-scope filtering (`document_ids`) to query specific reports or all indexed documents.
- **FR-2.4:** Maintain session conversation history and reformulate follow-up questions before vector search.
- **FR-2.5:** Filter retrieved chunks against a configurable `similarity_threshold` (default `0.35`, `top_k=5`).
- **FR-2.6:** Display inline citations and a dedicated **Source References** panel showing document name, page number, chunk index, similarity percentage, and verbatim excerpt.
- **FR-2.7:** Clearly state when uploaded documents lack sufficient information (`insufficient_context=True`) rather than fabricating answers.

### 4.3 Financial Analytics & Insights (`Dashboard` & `Financial Insights`)
- **FR-3.1:** Display KPI cards for Total Uploaded Documents, Total Indexed Vector Chunks, Total Questions Asked, and Processing Health.
- **FR-3.2:** Extract structured financial metrics (`revenue`, `net_profit`, `total_assets`, `total_liabilities`, `operating_cash_flow`, `investing_cash_flow`, `financing_cash_flow`, `free_cash_flow`) normalized to USD Millions with page/snippet provenance.
- **FR-3.3:** Visualize Revenue Trends, Revenue vs. Net Profit Comparison, Assets vs. Liabilities, and Cash Flow Analysis—rendering empty states when no document-backed metrics exist.
- **FR-3.4:** Provide an on-demand **Generate Grounded Executive Brief** action in Financial Insights.

### 4.4 Platform Configuration (`Settings`)
- **FR-4.1:** Allow runtime updates to Gemini LLM model (`gemini-3.5-flash-lite` default), embedding provider (`auto`, `gemini`, `local`), `similarity_threshold`, `top_k`, `chunk_size`, and `chunk_overlap`.
- **FR-4.2:** Provide a **Re-index All Documents** trigger when chunking or embedding settings change.

---

## 5. Non-Functional Requirements

- **Security:** API keys (`GEMINI_API_KEY` / `GOOGLE_API_KEY`) must reside exclusively in backend `.env`, environment variables, or Streamlit `st.secrets`—never exposed in frontend bundles or committed to Git.
- **Reliability & Persistence:** Persist ChromaDB vector collections (`backend/chroma_db/`), document metadata, extracted metrics, and chat history (`backend/app/data/store.json`); recover interrupted `processing` records to `failed` on startup.
- **Usability & Design:** Modern dark-navy (`#0B132B`) and crisp white SaaS interface with blue (`#2563EB`) accents, responsive desktop/mobile navigation, loading indicators, and actionable error messages.

---

## 6. Out of Scope (Current Release)
- OCR for image-only scanned PDFs (requires pre-OCR PDFs with selectable text).
- Multi-tenant authentication and role-based user accounts.
- Real-time market data feeds or external stock ticker APIs.
