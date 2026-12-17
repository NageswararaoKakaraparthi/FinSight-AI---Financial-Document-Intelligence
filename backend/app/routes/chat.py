from typing import Optional
from fastapi import APIRouter, HTTPException, Query, status

from app.models.schemas import ChatHistoryResponse, ChatRequest, ChatResponse
from app.services.chat_service import answer_financial_question
from app.services.storage import store
from app.utils.logger import get_logger

logger = get_logger("routes.chat")
router = APIRouter(tags=["Chat"])


@router.post("/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest) -> ChatResponse:
    try:
        return answer_financial_question(payload)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Error answering financial question")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RAG pipeline error: {exc}",
        ) from exc


@router.get("/chat/history", response_model=ChatHistoryResponse)
def get_chat_history(session_id: Optional[str] = Query(default=None)) -> ChatHistoryResponse:
    turns = store.list_chat_turns(session_id=session_id)
    return ChatHistoryResponse(turns=turns, total=len(turns))


@router.delete("/chat/history")
def delete_chat_history(session_id: Optional[str] = Query(default=None)) -> dict:
    cleared = store.clear_chat_turns(session_id=session_id)
    return {"message": "Conversation history cleared.", "cleared_turns": cleared}
