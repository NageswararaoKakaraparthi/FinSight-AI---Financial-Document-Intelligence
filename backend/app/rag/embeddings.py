import re
from functools import lru_cache
from langchain_core.embeddings import Embeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.config import config
from app.utils.logger import get_logger

logger = get_logger("embeddings")


class LocalSentenceTransformerEmbeddings(Embeddings):
    """LangChain-compatible wrapper around SentenceTransformers for offline/fallback embeddings."""

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._model = _load_sentence_transformer(model_name)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self._model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return [vec.tolist() for vec in vectors]

    def embed_query(self, text: str) -> list[float]:
        vector = self._model.encode([text], normalize_embeddings=True, show_progress_bar=False)[0]
        return vector.tolist()


@lru_cache(maxsize=2)
def _load_sentence_transformer(model_name: str):
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise ValueError(
            "Local embedding model (sentence-transformers) is not installed in this environment. "
            "Please configure GEMINI_API_KEY in Streamlit Secrets, .env, or Settings to use "
            "Google Generative AI Embeddings."
        ) from exc

    logger.info(f"Loading local SentenceTransformer model: {model_name}")
    try:
        return SentenceTransformer(model_name, local_files_only=True)
    except Exception:
        return SentenceTransformer(model_name)


def get_active_collection_name() -> str:
    """Return a ChromaDB collection name scoped to the active embedding model to prevent dimension mismatches."""
    provider = config.resolved_embedding_provider()
    if provider == "gemini":
        raw_name = f"finrag_gemini_{config.runtime.gemini_embedding_model}"
    else:
        raw_name = f"finrag_local_{config.runtime.local_embedding_model}"
    sanitized = re.sub(r"[^a-zA-Z0-9_-]", "_", raw_name).strip("_")
    return sanitized[:60]


def get_embedding_model() -> Embeddings:
    """Return the active LangChain Embeddings instance based on configuration and API availability."""
    provider = config.resolved_embedding_provider()
    if provider == "gemini":
        logger.info(f"Using GoogleGenerativeAIEmbeddings ({config.runtime.gemini_embedding_model})")
        return GoogleGenerativeAIEmbeddings(
            model=config.runtime.gemini_embedding_model,
            google_api_key=config.gemini_api_key,
        )

    logger.info(f"Using LocalSentenceTransformerEmbeddings ({config.runtime.local_embedding_model})")
    return LocalSentenceTransformerEmbeddings(config.runtime.local_embedding_model)
