from fastapi import APIRouter

from app.config import config
from app.models.schemas import HealthResponse
from app.rag.embeddings import get_active_collection_name
from app.rag.vector_store import vector_store
from app.services.storage import store

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    collection_name = get_active_collection_name()
    chunk_count = vector_store.count_chunks(collection_name)
    docs = store.list_documents()
    indexed_count = sum(1 for d in docs if d.status == "indexed")

    return HealthResponse(
        status="healthy",
        app="Financial Document Intelligence RAG API",
        gemini_configured=config.is_gemini_configured,
        active_embedding_provider=config.resolved_embedding_provider(),
        active_collection=collection_name,
        vector_store_chunks=chunk_count,
        indexed_documents=indexed_count,
        details={
            "gemini_model": config.runtime.gemini_model,
            "similarity_threshold": config.runtime.similarity_threshold,
            "top_k": config.runtime.top_k,
        },
    )
