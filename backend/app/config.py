import json
import os
import sys
from pathlib import Path
from typing import Literal
from dotenv import load_dotenv
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_ENV_PATH = BASE_DIR.parent / ".env"
ENV_PATH = BASE_DIR / ".env"

# Load .env files if present (override=False preserves real environment variables)
for _env_file in (ENV_PATH, ROOT_ENV_PATH):
    if _env_file.exists():
        load_dotenv(_env_file, override=False)


class RuntimeSettings(BaseModel):
    gemini_model: str = Field(default="gemini-3.5-flash-lite")
    gemini_embedding_model: str = Field(default="models/gemini-embedding-001")
    embedding_provider: Literal["auto", "gemini", "local"] = Field(default="auto")
    local_embedding_model: str = Field(default="all-MiniLM-L6-v2")
    chunk_size: int = Field(default=1000, ge=200, le=4000)
    chunk_overlap: int = Field(default=200, ge=0, le=1000)
    top_k: int = Field(default=5, ge=1, le=20)
    similarity_threshold: float = Field(default=0.35, ge=0.0, le=0.95)


class AppConfig:
    """Centralized configuration backed by environment variables and persistent runtime settings."""

    def __init__(self) -> None:
        self.base_dir: Path = BASE_DIR
        self.upload_dir: Path = self._resolve_dir(os.getenv("UPLOAD_DIR", "uploads"))
        self.chroma_dir: Path = self._resolve_dir(os.getenv("CHROMA_DB_DIR", "chroma_db"))
        self.data_dir: Path = self._resolve_dir("app/data")
        self.settings_file: Path = self.data_dir / "settings.json"
        self.max_file_size_mb: int = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
        self.host: str = os.getenv("HOST", "0.0.0.0")
        self.port: int = int(os.getenv("PORT", "8000"))

        cors_raw = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
        )
        self.cors_origins: list[str] = [o.strip() for o in cors_raw.split(",") if o.strip()]

        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.runtime: RuntimeSettings = self._load_runtime_settings()

    def _resolve_dir(self, value: str) -> Path:
        p = Path(value)
        return p if p.is_absolute() else (self.base_dir / p)

    @property
    def gemini_api_key(self) -> str:
        for env_file in (ENV_PATH, ROOT_ENV_PATH):
            if env_file.exists():
                load_dotenv(env_file, override=False)

        candidates = [
            os.getenv("GEMINI_API_KEY", ""),
            os.getenv("GOOGLE_API_KEY", ""),
        ]
        if "streamlit" in sys.modules:
            try:
                st_mod = sys.modules["streamlit"]
                if hasattr(st_mod, "session_state"):
                    candidates.insert(0, str(st_mod.session_state.get("session_gemini_api_key", "") or ""))
                if hasattr(st_mod, "secrets"):
                    candidates.append(str(st_mod.secrets.get("GEMINI_API_KEY") or ""))
                    candidates.append(str(st_mod.secrets.get("GOOGLE_API_KEY") or ""))
            except Exception:
                pass

        for raw in candidates:
            cleaned = raw.strip().strip('"').strip("'")
            if cleaned and cleaned != "your_gemini_api_key_here":
                return cleaned
        return ""

    @property
    def is_gemini_configured(self) -> bool:
        return bool(self.gemini_api_key)

    def resolved_embedding_provider(self) -> Literal["gemini", "local"]:
        pref = self.runtime.embedding_provider
        if pref == "gemini":
            return "gemini" if self.is_gemini_configured else "local"
        if pref == "local":
            return "local"
        return "gemini" if self.is_gemini_configured else "local"

    def _load_runtime_settings(self) -> RuntimeSettings:
        defaults = RuntimeSettings(
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            gemini_embedding_model=os.getenv("GEMINI_EMBEDDING_MODEL", "models/gemini-embedding-001"),
            embedding_provider=os.getenv("EMBEDDING_PROVIDER", "auto"),  # type: ignore[arg-type]
            local_embedding_model=os.getenv("LOCAL_EMBEDDING_MODEL", "all-MiniLM-L6-v2"),
            chunk_size=int(os.getenv("CHUNK_SIZE", "1000")),
            chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "200")),
            top_k=int(os.getenv("TOP_K", "5")),
            similarity_threshold=float(os.getenv("SIMILARITY_THRESHOLD", "0.35")),
        )
        if self.settings_file.exists():
            try:
                raw = json.loads(self.settings_file.read_text(encoding="utf-8"))
                return RuntimeSettings(**{**defaults.model_dump(), **raw})
            except Exception:
                return defaults
        return defaults

    def update_runtime_settings(self, updates: dict) -> RuntimeSettings:
        merged = {**self.runtime.model_dump(), **{k: v for k, v in updates.items() if v is not None}}
        if merged["chunk_overlap"] >= merged["chunk_size"]:
            merged["chunk_overlap"] = max(0, merged["chunk_size"] // 4)
        self.runtime = RuntimeSettings(**merged)
        self.settings_file.write_text(
            json.dumps(self.runtime.model_dump(), indent=2),
            encoding="utf-8",
        )
        return self.runtime


config = AppConfig()
