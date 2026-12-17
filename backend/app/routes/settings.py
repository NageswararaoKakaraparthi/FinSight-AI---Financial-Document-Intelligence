from fastapi import APIRouter

from app.config import config
from app.models.schemas import SettingsResponse, SettingsUpdateRequest

router = APIRouter(tags=["Settings"])


def _build_settings_response() -> SettingsResponse:
    return SettingsResponse(
        gemini_model=config.runtime.gemini_model,
        gemini_embedding_model=config.runtime.gemini_embedding_model,
        embedding_provider=config.runtime.embedding_provider,
        active_embedding_provider=config.resolved_embedding_provider(),
        local_embedding_model=config.runtime.local_embedding_model,
        chunk_size=config.runtime.chunk_size,
        chunk_overlap=config.runtime.chunk_overlap,
        top_k=config.runtime.top_k,
        similarity_threshold=config.runtime.similarity_threshold,
        api_key_configured=config.is_gemini_configured,
    )


@router.get("/settings", response_model=SettingsResponse)
def get_settings() -> SettingsResponse:
    return _build_settings_response()


@router.put("/settings", response_model=SettingsResponse)
def update_settings(payload: SettingsUpdateRequest) -> SettingsResponse:
    config.update_runtime_settings(payload.model_dump(exclude_none=True))
    return _build_settings_response()
