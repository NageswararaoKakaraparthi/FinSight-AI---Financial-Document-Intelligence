import os
import sys
from pathlib import Path

# Ensure ChromaDB uses modern SQLite on Linux containers (e.g. Streamlit Community Cloud)
try:
    __import__("pysqlite3")
    sys.modules["sqlite3"] = sys.modules.pop("pysqlite3")
except ImportError:
    pass

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
SAMPLE_DIR = ROOT_DIR / "sample_documents"
if not SAMPLE_DIR.exists() and (ROOT_DIR / "financial-rag" / "sample_documents").exists():
    SAMPLE_DIR = ROOT_DIR / "financial-rag" / "sample_documents"

# Locate backend/app regardless of whether repo root is financial-rag/, parent/, or flattened
_candidate_backend_dirs = [
    ROOT_DIR / "backend",
    ROOT_DIR,
    ROOT_DIR / "financial-rag" / "backend",
]
BACKEND_DIR = next((d for d in _candidate_backend_dirs if (d / "app" / "config.py").exists()), None)

st.set_page_config(
    page_title="FinSight AI — Financial Document Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

if BACKEND_DIR is None:
    st.error(
        "Missing `backend/app/` directory in this repository.\n\n"
        "To fix this on Streamlit Cloud, make sure your GitHub repository includes the "
        "`backend/app/` folder alongside `streamlit_app.py` and `requirements.txt` "
        "(you can skip `backend/.env`, `backend/.venv/`, `backend/uploads/`, and `backend/chroma_db/`)."
    )
    st.stop()

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def _sync_streamlit_secrets() -> None:
    """Bridge Streamlit Cloud st.secrets into os.environ before importing backend config."""
    secret_keys = (
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "GEMINI_MODEL",
        "GEMINI_EMBEDDING_MODEL",
        "EMBEDDING_PROVIDER",
    )
    try:
        if hasattr(st, "secrets"):
            for key in secret_keys:
                val = st.secrets.get(key)
                if val and not os.getenv(key):
                    os.environ[key] = str(val)
    except Exception:
        pass


_sync_streamlit_secrets()

from app.config import config  # noqa: E402
from app.models.schemas import ChatMessageItem, ChatRequest  # noqa: E402
from app.rag.embeddings import get_active_collection_name  # noqa: E402
from app.rag.vector_store import vector_store  # noqa: E402
from app.services.analytics_service import compute_analytics  # noqa: E402
from app.services.chat_service import answer_financial_question  # noqa: E402
from app.services.document_service import (  # noqa: E402
    list_all_documents,
    process_and_index_pdf,
    reindex_all_documents,
    remove_document,
)
from app.services.storage import store  # noqa: E402

SAMPLE_QUESTIONS = [
    "What was the company's total revenue in 2025?",
    "Compare revenue and net profit across two financial years.",
    "What are the company's major liabilities?",
    "Explain the company's cash flow position.",
    "What was the year-over-year revenue growth?",
    "Summarize the management discussion section.",
    "Identify the major financial risks mentioned in the report.",
]


def _inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        /* Dark Navy Sidebar */
        [data-testid="stSidebar"] {
            background-color: #0B132B;
            border-right: 1px solid #1C2B54;
        }
        [data-testid="stSidebar"] * {
            color: #E2E8F0;
        }
        [data-testid="stSidebar"] .stRadio label {
            padding: 0.45rem 0.65rem;
            border-radius: 0.6rem;
            transition: background 0.15s ease;
        }
        [data-testid="stSidebar"] .stRadio label:hover {
            background-color: #111C3D;
        }

        /* Hero Banner */
        .hero-banner {
            background: linear-gradient(120deg, #070D1F 0%, #0B132B 55%, #111C3D 100%);
            color: #FFFFFF;
            padding: 1.5rem 1.75rem;
            border-radius: 1rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 10px 25px -10px rgba(11, 19, 43, 0.45);
        }
        .hero-badge {
            display: inline-block;
            background: rgba(59, 130, 246, 0.22);
            color: #BFDBFE;
            font-size: 0.72rem;
            font-weight: 600;
            padding: 0.2rem 0.65rem;
            border-radius: 9999px;
            margin-bottom: 0.5rem;
        }

        /* KPI Cards */
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 0.9rem;
            padding: 1.1rem 1.2rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }
        .kpi-label {
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #64748B;
            margin-bottom: 0.35rem;
        }
        .kpi-value {
            font-size: 1.75rem;
            font-weight: 700;
            color: #0B132B;
            font-variant-numeric: tabular-nums;
            line-height: 1.2;
        }
        .kpi-sub {
            font-size: 0.75rem;
            color: #64748B;
            margin-top: 0.25rem;
        }

        /* Source Citation Card */
        .source-card {
            background: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-left: 3px solid #2563EB;
            border-radius: 0.75rem;
            padding: 0.85rem 0.95rem;
            margin-bottom: 0.75rem;
        }
        .source-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.5rem;
            margin-bottom: 0.35rem;
        }
        .source-title {
            font-size: 0.8rem;
            font-weight: 600;
            color: #0B132B;
        }
        .source-score {
            background: #EFF6FF;
            color: #1D4ED8;
            font-size: 0.7rem;
            font-weight: 600;
            padding: 0.15rem 0.5rem;
            border-radius: 9999px;
        }
        .source-excerpt {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 0.5rem;
            padding: 0.6rem 0.75rem;
            font-size: 0.78rem;
            line-height: 1.45;
            color: #334155;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _format_bytes(size: int) -> str:
    if size <= 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB"]
    idx = 0
    val = float(size)
    while val >= 1024 and idx < len(units) - 1:
        val /= 1024
        idx += 1
    return f"{val:.1f} {units[idx]}" if idx > 0 else f"{int(val)} B"


def _format_millions(val: float) -> str:
    sign = "-" if val < 0 else ""
    abs_val = abs(val)
    if abs_val >= 1000:
        return f"{sign}${abs_val / 1000:.2f}B"
    return f"{sign}${abs_val:,.1f}M"


def _load_sample_pdfs() -> tuple[int, list[str]]:
    if not SAMPLE_DIR.exists():
        return 0, ["Sample documents folder not found."]
    pdfs = sorted(SAMPLE_DIR.glob("*.pdf"))
    if not pdfs:
        return 0, ["No sample PDF files found in sample_documents/."]
    loaded = 0
    messages = []
    for pdf_path in pdfs:
        res = process_and_index_pdf(
            filename=pdf_path.name,
            content=pdf_path.read_bytes(),
            document_type="Auto-Detect",
        )
        messages.append(res.message)
        if not res.duplicate:
            loaded += 1
    return loaded, messages


def _render_financial_charts(analytics) -> None:
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("##### Revenue Trends (USD Millions)")
        if not analytics.revenue_trends:
            st.info("No revenue figures extracted yet. Upload an Annual Report or Income Statement PDF.")
        else:
            df = pd.DataFrame([p.model_dump() for p in analytics.revenue_trends])
            fig = go.Figure()
            fig.add_trace(
                go.Scatter(
                    x=df["period"],
                    y=df["revenue"],
                    mode="lines+markers",
                    name="Total Revenue",
                    line=dict(color="#2563EB", width=3),
                    fill="tozeroy",
                    fillcolor="rgba(37, 99, 235, 0.14)",
                    hovertemplate="Period: %{x}<br>Revenue: $%{y:,.1f}M<extra></extra>",
                )
            )
            fig.update_layout(
                height=300,
                margin=dict(l=16, r=16, t=16, b=16),
                paper_bgcolor="white",
                plot_bgcolor="white",
                yaxis_title="USD Millions",
            )
            st.plotly_chart(fig, width="stretch")

    with col2:
        st.markdown("##### Revenue vs. Net Profit Comparison")
        if not analytics.net_profit_comparison:
            st.info("No net profit figures extracted yet. Upload financial statements with Net Income rows.")
        else:
            df = pd.DataFrame([p.model_dump() for p in analytics.net_profit_comparison])
            fig = go.Figure()
            fig.add_trace(
                go.Bar(
                    x=df["period"],
                    y=df["revenue"],
                    name="Revenue",
                    marker_color="#0B132B",
                )
            )
            fig.add_trace(
                go.Bar(
                    x=df["period"],
                    y=df["net_profit"],
                    name="Net Profit",
                    marker_color="#2563EB",
                )
            )
            fig.update_layout(
                barmode="group",
                height=300,
                margin=dict(l=16, r=16, t=16, b=16),
                paper_bgcolor="white",
                plot_bgcolor="white",
                yaxis_title="USD Millions",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig, width="stretch")

    col3, col4 = st.columns(2)

    with col3:
        st.markdown("##### Assets vs. Liabilities")
        if not analytics.assets_vs_liabilities:
            st.info("No balance sheet figures extracted yet. Upload a Balance Sheet or Annual Report.")
        else:
            df = pd.DataFrame([p.model_dump() for p in analytics.assets_vs_liabilities])
            fig = go.Figure()
            fig.add_trace(
                go.Bar(
                    x=df["period"],
                    y=df["total_assets"],
                    name="Total Assets",
                    marker_color="#0F172A",
                )
            )
            fig.add_trace(
                go.Bar(
                    x=df["period"],
                    y=df["total_liabilities"],
                    name="Total Liabilities",
                    marker_color="#64748B",
                )
            )
            fig.update_layout(
                barmode="group",
                height=300,
                margin=dict(l=16, r=16, t=16, b=16),
                paper_bgcolor="white",
                plot_bgcolor="white",
                yaxis_title="USD Millions",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig, width="stretch")

    with col4:
        st.markdown("##### Cash Flow Analysis")
        if not analytics.cash_flow_analysis:
            st.info("No cash flow metrics extracted yet. Upload a Cash Flow Statement or Annual Report.")
        else:
            df = pd.DataFrame([p.model_dump() for p in analytics.cash_flow_analysis])
            fig = go.Figure()
            series = [
                ("operating_cash_flow", "Operating CF", "#2563EB"),
                ("investing_cash_flow", "Investing CF", "#0EA5E9"),
                ("financing_cash_flow", "Financing CF", "#6366F1"),
                ("free_cash_flow", "Free Cash Flow", "#10B981"),
            ]
            for col_name, label, color in series:
                if col_name in df and df[col_name].notna().any():
                    fig.add_trace(
                        go.Bar(
                            x=df["period"],
                            y=df[col_name],
                            name=label,
                            marker_color=color,
                        )
                    )
            fig.update_layout(
                barmode="group",
                height=300,
                margin=dict(l=16, r=16, t=16, b=16),
                paper_bgcolor="white",
                plot_bgcolor="white",
                yaxis_title="USD Millions",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig, width="stretch")


def render_dashboard(analytics, docs) -> None:
    st.markdown(
        """
        <div class="hero-banner">
            <span class="hero-badge">Retrieval-Augmented Generation Platform</span>
            <h2 style="margin:0; font-size:1.65rem; font-weight:700;">FinSight AI — Financial Document Intelligence</h2>
            <p style="margin:0.4rem 0 0 0; color:#CBD5E1; font-size:0.92rem;">
                Upload annual reports, balance sheets, income statements, and cash flow PDFs to index
                semantic embeddings in ChromaDB and ask cited questions powered by Gemini.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not config.is_gemini_configured:
        st.warning(
            "**Gemini API Key Not Detected:** Semantic PDF indexing and ChromaDB search are active using "
            "local embeddings. To enable full Gemini LLM answer generation, add `GEMINI_API_KEY` in "
            "Streamlit App Secrets (or enter a session key in **Settings**)."
        )

    if len(docs) == 0:
        c_empty, c_btn = st.columns([3, 1])
        with c_empty:
            st.info(
                "No financial PDFs are indexed yet. Upload your own PDFs in **Document Library** "
                "or load the included Aurora Cloud Technologies sample reports to explore immediately."
            )
        with c_btn:
            if st.button("Load Sample Financial PDFs", type="primary", width="stretch"):
                with st.spinner("Extracting, chunking, and indexing sample PDFs into ChromaDB..."):
                    loaded, msgs = _load_sample_pdfs()
                st.success(f"Indexed {loaded} sample document(s).")
                st.rerun()

    status = analytics.processing_status
    k1, k2, k3, k4 = st.columns(4)
    kpis = [
        (k1, "Uploaded Documents", str(analytics.total_documents), f"{status.indexed} indexed in knowledge base"),
        (k2, "Indexed Vector Chunks", str(analytics.total_chunks), f"Provider: {config.resolved_embedding_provider()}"),
        (k3, "Questions Asked", str(analytics.total_questions_asked), "Context-grounded RAG queries"),
        (
            k4,
            "Processing Health",
            "100%" if status.failed == 0 else f"{status.indexed}/{analytics.total_documents}",
            f"{status.indexed} ready • {status.failed} failed",
        ),
    ]
    for col, label, val, sub in kpis:
        with col:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">{label}</div>
                    <div class="kpi-value">{val}</div>
                    <div class="kpi-sub">{sub}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("### Extracted Financial Analytics")
    st.caption("Charts render exclusively from metrics verified in your uploaded financial documents.")
    _render_financial_charts(analytics)

    st.markdown("### Recent Document Activity")
    if not docs:
        st.caption("No documents uploaded yet.")
    else:
        rows = [
            {
                "Document": d.filename,
                "Category": d.document_type,
                "Pages": d.page_count,
                "Chunks": d.chunk_count,
                "Metrics Extracted": d.extracted_metrics_count,
                "Size": _format_bytes(d.file_size_bytes),
                "Status": d.status,
            }
            for d in docs[:10]
        ]
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)


def render_document_library(docs) -> None:
    st.subheader("Document Library")
    st.caption(
        "Upload financial PDFs to automatically extract text, chunk pages, compute embeddings, "
        "and persist vectors in ChromaDB."
    )

    col_up, col_sample = st.columns([3, 1])
    with col_up:
        doc_type = st.selectbox(
            "Document Category",
            [
                "Auto-Detect",
                "Annual Report",
                "Balance Sheet",
                "Income Statement",
                "Cash Flow Statement",
                "Financial Research Report",
            ],
        )
    with col_sample:
        st.write("")
        st.write("")
        if st.button("Load Sample PDFs", width="stretch"):
            with st.spinner("Indexing sample financial PDFs..."):
                _, msgs = _load_sample_pdfs()
            st.success(" ".join(msgs))
            st.rerun()

    uploaded_files = st.file_uploader(
        "Upload Financial PDF(s)",
        type=["pdf"],
        accept_multiple_files=True,
        help="Supports annual reports, balance sheets, income statements, cash flow statements, and research reports (up to 50 MB).",
    )

    if uploaded_files and st.button("Process & Index Selected PDF(s)", type="primary"):
        successes = []
        errors = []
        with st.spinner("Extracting text via PyPDF, chunking with LangChain, and storing embeddings in ChromaDB..."):
            for f in uploaded_files:
                try:
                    res = process_and_index_pdf(
                        filename=f.name,
                        content=f.read(),
                        document_type=doc_type,
                    )
                    successes.append(res.message)
                except Exception as exc:
                    errors.append(f"{f.name}: {exc}")
        if successes:
            st.success(" ".join(successes))
        if errors:
            st.error(" | ".join(errors))
        st.rerun()

    st.divider()
    search_q = st.text_input("Filter documents", placeholder="Search by filename, category, or status...")
    filtered = [
        d
        for d in docs
        if not search_q.strip()
        or search_q.lower() in d.filename.lower()
        or search_q.lower() in d.document_type.lower()
        or search_q.lower() in d.status.lower()
    ]

    if not filtered:
        st.info("No documents match your filter, or the Document Library is empty.")
        return

    for doc in filtered:
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([3.5, 2, 1.5, 1])
            with c1:
                st.markdown(f"**{doc.filename}**")
                st.caption(f"ID: `{doc.document_id}` • Category: {doc.document_type}")
            with c2:
                st.write(f"Pages: **{doc.page_count}** • Chunks: **{doc.chunk_count}**")
                st.caption(f"Extracted Metrics: {doc.extracted_metrics_count} • Size: {_format_bytes(doc.file_size_bytes)}")
            with c3:
                badge = "🟢 Indexed" if doc.status == "indexed" else ("🔴 Failed" if doc.status == "failed" else "🟡 Processing")
                st.write(badge)
                if doc.error_message:
                    st.caption(doc.error_message)
            with c4:
                if st.button("Delete", key=f"del_{doc.document_id}", type="secondary", width="stretch"):
                    res = remove_document(doc.document_id)
                    st.toast(res.message)
                    st.rerun()


def render_assistant(docs) -> None:
    st.subheader("AI Financial Assistant")
    indexed_docs = [d for d in docs if d.status == "indexed"]
    st.caption(f"Grounded in {len(indexed_docs)} indexed PDF document(s) stored in ChromaDB.")

    if "selected_sources_turn_id" not in st.session_state:
        st.session_state.selected_sources_turn_id = None

    left_col, right_col = st.columns([1.85, 1.0], gap="large")

    with left_col:
        doc_options = {d.filename: d.document_id for d in indexed_docs}
        selected_names = st.multiselect(
            "Document Scope (leave empty to search all indexed documents)",
            options=list(doc_options.keys()),
        )
        selected_doc_ids = [doc_options[name] for name in selected_names] or None

        turns = store.list_chat_turns(session_id="default")

        if turns:
            c_hist, c_clr = st.columns([4, 1])
            with c_clr:
                if st.button("Clear Chat", width="stretch"):
                    store.clear_chat_turns(session_id="default")
                    st.session_state.selected_sources_turn_id = None
                    st.rerun()

        if not turns:
            st.markdown("##### Sample Questions (click to ask)")
            q_cols = st.columns(2)
            for idx, sq in enumerate(SAMPLE_QUESTIONS):
                with q_cols[idx % 2]:
                    if st.button(sq, key=f"sq_{idx}", width="stretch"):
                        st.session_state.pending_question = sq
                        st.rerun()

        for turn in turns:
            with st.chat_message("user"):
                st.markdown(turn.question)
            with st.chat_message("assistant"):
                st.markdown(turn.answer)
                if turn.sources:
                    pills = " • ".join(f"`{s.document_name} (p.{s.page_number})`" for s in turn.sources)
                    st.caption(f"Sources: {pills}")
                    if st.button("Inspect Sources →", key=f"src_{turn.id}"):
                        st.session_state.selected_sources_turn_id = turn.id
                        st.rerun()

        prompt = st.chat_input(
            "Ask a financial question or follow-up..."
            if indexed_docs
            else "Upload a financial PDF in Document Library first..."
        )
        pending = st.session_state.pop("pending_question", None)
        query = pending or prompt

        if query:
            history = []
            for t in turns[-4:]:
                history.append(ChatMessageItem(role="user", content=t.question))
                history.append(ChatMessageItem(role="assistant", content=t.answer))

            with st.chat_message("user"):
                st.markdown(query)
            with st.chat_message("assistant"):
                with st.spinner("Retrieving relevant ChromaDB chunks and generating grounded response..."):
                    try:
                        res = answer_financial_question(
                            ChatRequest(
                                question=query,
                                session_id="default",
                                document_ids=selected_doc_ids,
                                conversation_history=history,
                            )
                        )
                        st.markdown(res.answer)
                        latest = store.list_chat_turns(session_id="default")
                        if latest:
                            st.session_state.selected_sources_turn_id = latest[-1].id
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Error answering question: {exc}")

    with right_col:
        st.markdown("#### Source References Panel")
        turns = store.list_chat_turns(session_id="default")
        active_turn = None
        if turns:
            target_id = st.session_state.selected_sources_turn_id
            active_turn = next((t for t in turns if t.id == target_id), turns[-1])

        if not active_turn or not active_turn.sources:
            st.info(
                "Ask a question or click **Inspect Sources** on any response to view exact PDF "
                "document names, page numbers, similarity scores, and verbatim excerpts."
            )
        else:
            st.caption(
                f"Showing {len(active_turn.sources)} retrieved chunk(s) • Model: `{active_turn.model_used}`"
            )
            for src in active_turn.sources:
                st.markdown(
                    f"""
                    <div class="source-card">
                        <div class="source-header">
                            <span class="source-title">{src.document_name} — Page {src.page_number}</span>
                            <span class="source-score">{src.similarity_score * 100:.0f}% match</span>
                        </div>
                        <div style="font-size:0.72rem; color:#64748B; margin-bottom:0.4rem;">
                            Chunk #{src.chunk_index}
                        </div>
                        <div class="source-excerpt">“{src.excerpt}”</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


def render_insights(analytics, docs) -> None:
    c_head, c_btn = st.columns([3, 1.3])
    with c_head:
        st.subheader("Financial Insights & Provenance")
        st.caption(
            "Quantitative metrics and grounded executive analysis derived strictly from uploaded documents."
        )
    with c_btn:
        indexed_count = sum(1 for d in docs if d.status == "indexed")
        if st.button(
            "Generate Grounded Executive Brief",
            type="primary",
            disabled=indexed_count == 0,
            width="stretch",
        ):
            with st.spinner("Synthesizing executive financial & risk brief from indexed PDFs..."):
                try:
                    brief_res = answer_financial_question(
                        ChatRequest(
                            question=(
                                "Provide a structured executive summary of revenue, profitability, "
                                "balance sheet liabilities, cash flow position, and key financial risks "
                                "mentioned across the uploaded documents."
                            ),
                            session_id="insights-brief",
                            top_k=8,
                        )
                    )
                    st.session_state.latest_insights_brief = brief_res
                except Exception as exc:
                    st.error(str(exc))

    if "latest_insights_brief" in st.session_state and st.session_state.latest_insights_brief:
        brief = st.session_state.latest_insights_brief
        with st.container(border=True):
            st.markdown(f"**RAG Executive Financial & Risk Brief** (`{brief.model_used}`)")
            st.markdown(brief.answer)
            if brief.sources:
                st.caption(
                    "Citations: "
                    + ", ".join(f"{s.document_name} (p.{s.page_number})" for s in brief.sources)
                )

    _render_financial_charts(analytics)

    st.markdown("### Extracted Financial Metrics Provenance")
    if not analytics.extracted_metrics:
        st.info(
            "No quantitative financial metrics extracted yet. Upload financial statements in "
            "Document Library to inspect extracted figures and exact page citations."
        )
    else:
        rows = [
            {
                "Metric": m.metric_label,
                "Period": m.period,
                "Normalized Value": _format_millions(m.value),
                "Source Document": m.document_name,
                "Page": f"p.{m.page_number}",
                "Evidence Snippet": m.evidence_snippet,
            }
            for m in analytics.extracted_metrics
        ]
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)


def render_settings() -> None:
    st.subheader("Platform Settings")
    st.caption(
        "Configure Gemini LLM models, embedding provider, chunking parameters, and retrieval thresholds."
    )

    with st.container(border=True):
        st.markdown("**Gemini API Key Status**")
        if config.is_gemini_configured:
            st.success("`GEMINI_API_KEY` is configured on the backend.")
        else:
            st.warning(
                "`GEMINI_API_KEY` is not set in `st.secrets` or `backend/.env`. "
                "You can enter a temporary session-only key below (stored only in memory for this session)."
            )
        session_key = st.text_input(
            "Session Gemini API Key (optional override, password-masked)",
            type="password",
            placeholder="Paste Gemini API key for this session...",
        )
        if st.button("Apply Session Key") and session_key.strip():
            cleaned_key = session_key.strip()
            st.session_state["session_gemini_api_key"] = cleaned_key
            os.environ["GEMINI_API_KEY"] = cleaned_key
            st.success("Session Gemini API key applied.")
            st.rerun()

    with st.form("rag_settings_form"):
        c1, c2 = st.columns(2)
        with c1:
            model_options = [
                "gemini-3.5-flash-lite",
                "gemini-3.5-flash",
                "gemini-2.5-pro",
            ]
            gemini_model = st.selectbox(
                "Gemini LLM Model",
                model_options,
                index=model_options.index(config.runtime.gemini_model)
                if config.runtime.gemini_model in model_options
                else 0,
            )
            similarity_threshold = st.slider(
                "Retrieval Similarity Threshold",
                min_value=0.0,
                max_value=0.90,
                value=float(config.runtime.similarity_threshold),
                step=0.05,
            )
            chunk_size = st.number_input(
                "Chunk Size (characters)",
                min_value=200,
                max_value=4000,
                value=int(config.runtime.chunk_size),
                step=100,
            )
        with c2:
            embedding_provider = st.selectbox(
                "Embedding Provider",
                ["auto", "gemini", "local"],
                index=["auto", "gemini", "local"].index(config.runtime.embedding_provider),
            )
            top_k = st.number_input(
                "Top-K Retrieved Chunks",
                min_value=1,
                max_value=20,
                value=int(config.runtime.top_k),
                step=1,
            )
            chunk_overlap = st.number_input(
                "Chunk Overlap (characters)",
                min_value=0,
                max_value=1000,
                value=int(config.runtime.chunk_overlap),
                step=50,
            )

        submitted = st.form_submit_button("Save Configuration", type="primary")
        if submitted:
            config.update_runtime_settings(
                {
                    "gemini_model": gemini_model,
                    "embedding_provider": embedding_provider,
                    "similarity_threshold": similarity_threshold,
                    "top_k": int(top_k),
                    "chunk_size": int(chunk_size),
                    "chunk_overlap": int(chunk_overlap),
                }
            )
            st.success("RAG configuration saved.")
            st.rerun()

    if st.button("Re-index All Stored Documents"):
        with st.spinner("Re-chunking and re-embedding stored PDFs..."):
            res = reindex_all_documents()
        st.success(f"Re-indexing complete: {res['reindexed']} updated, {res['failed']} failed.")


def main() -> None:
    _inject_custom_css()

    # Recover any interrupted processing records once per startup
    for doc in store.list_documents():
        if doc.status == "processing":
            doc.status = "failed"
            doc.error_message = "Processing was interrupted before completion."
            store.upsert_document(doc)

    with st.sidebar:
        st.markdown("## FinSight AI")
        st.caption("Financial Document Intelligence")
        st.divider()
        page = st.radio(
            "Navigation",
            [
                "Dashboard",
                "Document Library",
                "AI Financial Assistant",
                "Financial Insights",
                "Settings",
            ],
            label_visibility="collapsed",
        )
        st.divider()
        collection = get_active_collection_name()
        chunk_count = vector_store.count_chunks(collection)
        st.markdown("**System Status**")
        st.caption(f"LLM (Gemini): {'Connected' if config.is_gemini_configured else 'Key Needed'}")
        st.caption(f"Embeddings: {config.resolved_embedding_provider()}")
        st.caption(f"ChromaDB Chunks: {chunk_count}")

    docs = list_all_documents()
    analytics = compute_analytics()

    if page == "Dashboard":
        render_dashboard(analytics, docs)
    elif page == "Document Library":
        render_document_library(docs)
    elif page == "AI Financial Assistant":
        render_assistant(docs)
    elif page == "Financial Insights":
        render_insights(analytics, docs)
    elif page == "Settings":
        render_settings()


if __name__ == "__main__":
    main()
