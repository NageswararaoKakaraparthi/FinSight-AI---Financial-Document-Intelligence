from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import config
from app.routes import analytics, chat, documents, health, settings
from app.services.storage import store
from app.utils.logger import get_logger

logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Financial Document Intelligence RAG API")
    # Recover any documents stuck in 'processing' from an interrupted run
    for doc in store.list_documents():
        if doc.status == "processing":
            doc.status = "failed"
            doc.error_message = "Processing was interrupted before completion."
            store.upsert_document(doc)
    logger.info(
        f"Gemini configured: {config.is_gemini_configured} | "
        f"Embedding provider: {config.resolved_embedding_provider()} | "
        f"ChromaDB dir: {config.chroma_dir}"
    )
    yield
    logger.info("Shutting down Financial Document Intelligence RAG API")


app = FastAPI(
    title="Financial Document Intelligence – RAG API",
    description=(
        "Production-style Retrieval-Augmented Generation platform for financial PDF ingestion, "
        "ChromaDB semantic indexing, and Gemini-powered grounded Q&A with page citations."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(analytics.router)
app.include_router(settings.router)


@app.get("/")
def root() -> dict:
    return {
        "name": "Financial Document Intelligence – RAG API",
        "docs": "/docs",
        "health": "/health",
    }
