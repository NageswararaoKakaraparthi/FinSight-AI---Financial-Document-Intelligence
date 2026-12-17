from datetime import datetime, timezone
import uuid

from app.models.schemas import ChatMessageItem, ChatRequest, ChatResponse, StoredChatTurn
from app.rag.pipeline import run_rag_query
from app.services.storage import store


def answer_financial_question(payload: ChatRequest) -> ChatResponse:
    docs = store.list_documents()
    indexed_docs = [d for d in docs if d.status == "indexed"]

    # If client did not send conversation_history, load recent turns for this session
    history = list(payload.conversation_history)
    if not history:
        prior = store.list_chat_turns(session_id=payload.session_id)
        for turn in prior[-6:]:
            history.append(ChatMessageItem(role="user", content=turn.question))
            history.append(ChatMessageItem(role="assistant", content=turn.answer))

    result = run_rag_query(
        question=payload.question,
        conversation_history=history,
        document_ids=payload.document_ids,
        top_k=payload.top_k,
        similarity_threshold=payload.similarity_threshold,
        has_indexed_documents=len(indexed_docs) > 0,
    )

    now_iso = datetime.now(timezone.utc).isoformat()
    turn = StoredChatTurn(
        id=uuid.uuid4().hex[:12],
        session_id=payload.session_id,
        question=payload.question,
        answer=result.answer,
        sources=result.sources,
        model_used=result.model_used,
        insufficient_context=result.insufficient_context,
        timestamp=now_iso,
    )
    store.append_chat_turn(turn)

    return ChatResponse(
        answer=result.answer,
        sources=result.sources,
        session_id=payload.session_id,
        model_used=result.model_used,
        llm_configured=result.llm_configured,
        insufficient_context=result.insufficient_context,
        retrieved_count=result.retrieved_count,
        threshold_used=result.threshold_used,
        timestamp=now_iso,
    )
