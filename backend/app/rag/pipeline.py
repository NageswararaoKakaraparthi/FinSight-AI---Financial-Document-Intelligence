from dataclasses import dataclass
from typing import Optional
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import AIMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import config
from app.models.schemas import ChatMessageItem, SourceCitation
from app.rag.vector_store import vector_store
from app.utils.logger import get_logger

logger = get_logger("rag_pipeline")

FINANCIAL_SYSTEM_PROMPT = """You are FinSight AI, an institutional-grade Financial Document Intelligence Assistant.

STRICT GROUNDING & CITATION RULES:
1. Answer the user's question ONLY using the retrieved financial document excerpts provided in the Context section below.
2. Cite your sources inline after every claim or figure using the exact format: [Document Name, Page X].
3. NEVER fabricate, extrapolate, or guess any financial numbers, dates, percentages, risks, or citations not explicitly present in the Context.
4. If the retrieved Context does not contain enough information to answer the question (or only partially answers it), clearly state what is missing and say: "The uploaded financial documents do not contain sufficient information to answer this fully."
5. Present numerical comparisons clearly (use bullet points or concise Markdown tables when comparing multiple years or financial metrics).
6. Preserve exact units (e.g., USD Millions, Billions, %) as stated in the source text.

Retrieved Document Context:
{context}
"""

CONDENSE_QUESTION_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Given the conversation history and a follow-up financial question, rewrite the follow-up "
            "question into a concise, self-contained search query suitable for retrieving relevant passages "
            "from financial statements and annual reports. Do NOT answer the question. Return only the rewritten query.",
        ),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{question}"),
    ]
)

ANSWER_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", FINANCIAL_SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{question}"),
    ]
)


@dataclass
class RAGResult:
    answer: str
    sources: list[SourceCitation]
    model_used: str
    llm_configured: bool
    insufficient_context: bool
    retrieved_count: int
    threshold_used: float


def _build_langchain_history(history: list[ChatMessageItem]) -> list:
    messages = []
    # Keep last 8 turns to preserve context window
    for item in history[-8:]:
        if item.role == "user":
            messages.append(HumanMessage(content=item.content))
        else:
            messages.append(AIMessage(content=item.content))
    return messages


def _format_context(retrieved: list[tuple[Document, float]]) -> str:
    blocks = []
    for idx, (doc, score) in enumerate(retrieved, start=1):
        doc_name = doc.metadata.get("document_name", "Unknown Document")
        page_num = doc.metadata.get("page_number", "?")
        blocks.append(
            f"--- Excerpt {idx} [Source: {doc_name}, Page {page_num} | Relevance: {score:.2f}] ---\n"
            f"{doc.page_content}"
        )
    return "\n\n".join(blocks)


def _to_citations(retrieved: list[tuple[Document, float]]) -> list[SourceCitation]:
    citations: list[SourceCitation] = []
    for doc, score in retrieved:
        excerpt = doc.page_content.strip()
        if len(excerpt) > 420:
            excerpt = excerpt[:417].rstrip() + "..."
        citations.append(
            SourceCitation(
                document_id=str(doc.metadata.get("document_id", "")),
                document_name=str(doc.metadata.get("document_name", "Unknown")),
                page_number=int(doc.metadata.get("page_number", 1)),
                chunk_index=int(doc.metadata.get("chunk_index", 0)),
                similarity_score=score,
                excerpt=excerpt,
            )
        )
    return citations


FALLBACK_GEMINI_MODEL = "gemini-3.5-flash-lite"


def _get_gemini_llm(temperature: float = 0.1, model_name: Optional[str] = None) -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=model_name or config.runtime.gemini_model,
        google_api_key=config.gemini_api_key,
        temperature=temperature,
        max_retries=2,
    )


def run_rag_query(
    question: str,
    conversation_history: list[ChatMessageItem],
    document_ids: Optional[list[str]] = None,
    top_k: Optional[int] = None,
    similarity_threshold: Optional[float] = None,
    has_indexed_documents: bool = True,
) -> RAGResult:
    """Execute the full Retrieval-Augmented Generation pipeline."""
    effective_top_k = top_k or config.runtime.top_k
    effective_threshold = (
        similarity_threshold
        if similarity_threshold is not None
        else config.runtime.similarity_threshold
    )

    if not has_indexed_documents:
        return RAGResult(
            answer=(
                "No indexed financial documents are currently available in the Document Library. "
                "Please upload one or more financial PDFs (such as an Annual Report, Income Statement, "
                "Balance Sheet, or Cash Flow Statement) before asking questions."
            ),
            sources=[],
            model_used=config.runtime.gemini_model if config.is_gemini_configured else "retrieval-only",
            llm_configured=config.is_gemini_configured,
            insufficient_context=True,
            retrieved_count=0,
            threshold_used=effective_threshold,
        )

    lc_history = _build_langchain_history(conversation_history)
    search_query = question.strip()

    # Contextualize follow-up queries when conversation history is present
    if lc_history and config.is_gemini_configured:
        try:
            llm_condense = _get_gemini_llm(temperature=0.0)
            condense_chain = CONDENSE_QUESTION_PROMPT | llm_condense | StrOutputParser()
            reformulated = condense_chain.invoke(
                {"chat_history": lc_history, "question": search_query}
            ).strip()
            if reformulated:
                logger.info(f"Reformulated follow-up query: '{search_query}' -> '{reformulated}'")
                search_query = reformulated
        except Exception as exc:
            logger.warning(f"Query reformulation skipped due to error: {exc}")
    elif lc_history:
        # Lightweight query enrichment with previous user turn when offline
        prev_users = [m.content for m in conversation_history if m.role == "user"]
        if prev_users and len(search_query.split()) <= 8:
            search_query = f"{prev_users[-1]} {search_query}"

    # Retrieve relevant chunks from ChromaDB above the similarity threshold
    retrieved = vector_store.similarity_search(
        query=search_query,
        top_k=effective_top_k,
        similarity_threshold=effective_threshold,
        document_ids=document_ids,
    )

    citations = _to_citations(retrieved)

    if not retrieved:
        return RAGResult(
            answer=(
                "The uploaded financial documents do not contain sufficient relevant information "
                f"matching your query above the current similarity threshold ({effective_threshold:.2f}). "
                "Try rephrasing your question, uploading the relevant financial report, or lowering "
                "the retrieval similarity threshold in Settings."
            ),
            sources=[],
            model_used=config.runtime.gemini_model if config.is_gemini_configured else "retrieval-only",
            llm_configured=config.is_gemini_configured,
            insufficient_context=True,
            retrieved_count=0,
            threshold_used=effective_threshold,
        )

    if not config.is_gemini_configured:
        return RAGResult(
            answer=(
                "Gemini API key is not configured in `backend/.env` (`GEMINI_API_KEY`). "
                f"Vector retrieval successfully matched {len(citations)} relevant source excerpt(s) "
                "from your uploaded documents (see the Source References panel). "
                "Add a valid `GEMINI_API_KEY` to `backend/.env` and restart or retry to generate "
                "full Gemini-synthesized answers."
            ),
            sources=citations,
            model_used="gemini-unconfigured",
            llm_configured=False,
            insufficient_context=False,
            retrieved_count=len(citations),
            threshold_used=effective_threshold,
        )

    context_text = _format_context(retrieved)
    model_used = config.runtime.gemini_model
    invoke_payload = {
        "context": context_text,
        "chat_history": lc_history,
        "question": question.strip(),
    }

    try:
        llm = _get_gemini_llm(temperature=0.1, model_name=model_used)
        answer_text = (ANSWER_PROMPT | llm | StrOutputParser()).invoke(invoke_payload).strip()
    except Exception as exc:
        err_str = str(exc)
        is_deprecated = "NOT_FOUND" in err_str or "404" in err_str or "no longer available" in err_str.lower()
        if is_deprecated and model_used != FALLBACK_GEMINI_MODEL:
            logger.warning(
                f"Model '{model_used}' unavailable ({err_str}); retrying with '{FALLBACK_GEMINI_MODEL}'."
            )
            try:
                model_used = FALLBACK_GEMINI_MODEL
                llm_fallback = _get_gemini_llm(temperature=0.1, model_name=model_used)
                answer_text = (ANSWER_PROMPT | llm_fallback | StrOutputParser()).invoke(invoke_payload).strip()
            except Exception as fallback_exc:
                logger.error(f"Gemini fallback generation failed: {fallback_exc}")
                raise RuntimeError(f"Gemini API generation failed: {fallback_exc}") from fallback_exc
        else:
            logger.error(f"Gemini LLM generation failed: {exc}")
            raise RuntimeError(f"Gemini API generation failed: {exc}") from exc

    insufficient_markers = [
        "do not contain sufficient information",
        "does not contain sufficient information",
        "not mentioned in the provided",
        "no information provided in the",
    ]
    is_insufficient = any(marker in answer_text.lower() for marker in insufficient_markers)

    return RAGResult(
        answer=answer_text,
        sources=citations,
        model_used=model_used,
        llm_configured=True,
        insufficient_context=is_insufficient,
        retrieved_count=len(citations),
        threshold_used=effective_threshold,
    )
