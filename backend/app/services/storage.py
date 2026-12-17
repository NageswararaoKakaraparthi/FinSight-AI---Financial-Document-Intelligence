import json
from pathlib import Path
from threading import Lock
from typing import Optional

from app.config import config
from app.models.schemas import DocumentRecord, ExtractedMetric, StoredChatTurn


class PersistentStore:
    """Thread-safe JSON persistence for document metadata, extracted financial metrics, and chat logs."""

    def __init__(self, store_path: Optional[Path] = None) -> None:
        self.path = store_path or (config.data_dir / "store.json")
        self.lock = Lock()
        self._ensure_initialized()

    def _ensure_initialized(self) -> None:
        if not self.path.exists():
            self._write_raw(
                {
                    "documents": {},
                    "metrics": [],
                    "chat_turns": [],
                    "total_questions_asked": 0,
                }
            )

    def _read_raw(self) -> dict:
        self._ensure_initialized()
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write_raw(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def list_documents(self) -> list[DocumentRecord]:
        with self.lock:
            data = self._read_raw()
            docs = [DocumentRecord(**d) for d in data["documents"].values()]
            docs.sort(key=lambda d: d.uploaded_at, reverse=True)
            return docs

    def get_document(self, document_id: str) -> Optional[DocumentRecord]:
        with self.lock:
            data = self._read_raw()
            raw = data["documents"].get(document_id)
            return DocumentRecord(**raw) if raw else None

    def find_by_hash(self, file_hash: str) -> Optional[DocumentRecord]:
        with self.lock:
            data = self._read_raw()
            for raw in data["documents"].values():
                if raw.get("file_hash") == file_hash and raw.get("status") == "indexed":
                    return DocumentRecord(**raw)
            return None

    def upsert_document(self, doc: DocumentRecord) -> None:
        with self.lock:
            data = self._read_raw()
            data["documents"][doc.document_id] = doc.model_dump()
            self._write_raw(data)

    def delete_document(self, document_id: str) -> bool:
        with self.lock:
            data = self._read_raw()
            existed = document_id in data["documents"]
            if existed:
                del data["documents"][document_id]
            data["metrics"] = [m for m in data["metrics"] if m.get("document_id") != document_id]
            self._write_raw(data)
            return existed

    def replace_document_metrics(self, document_id: str, metrics: list[ExtractedMetric]) -> None:
        with self.lock:
            data = self._read_raw()
            remaining = [m for m in data["metrics"] if m.get("document_id") != document_id]
            remaining.extend([m.model_dump() for m in metrics])
            data["metrics"] = remaining
            self._write_raw(data)

    def list_metrics(self) -> list[ExtractedMetric]:
        with self.lock:
            data = self._read_raw()
            return [ExtractedMetric(**m) for m in data.get("metrics", [])]

    def append_chat_turn(self, turn: StoredChatTurn) -> None:
        with self.lock:
            data = self._read_raw()
            data["chat_turns"].append(turn.model_dump())
            # Keep most recent 200 turns persisted
            if len(data["chat_turns"]) > 200:
                data["chat_turns"] = data["chat_turns"][-200:]
            data["total_questions_asked"] = int(data.get("total_questions_asked", 0)) + 1
            self._write_raw(data)

    def list_chat_turns(self, session_id: Optional[str] = None) -> list[StoredChatTurn]:
        with self.lock:
            data = self._read_raw()
            turns = [StoredChatTurn(**t) for t in data.get("chat_turns", [])]
            if session_id:
                turns = [t for t in turns if t.session_id == session_id]
            return turns

    def clear_chat_turns(self, session_id: Optional[str] = None) -> int:
        with self.lock:
            data = self._read_raw()
            before = len(data.get("chat_turns", []))
            if session_id:
                data["chat_turns"] = [
                    t for t in data.get("chat_turns", []) if t.get("session_id") != session_id
                ]
            else:
                data["chat_turns"] = []
            after = len(data["chat_turns"])
            self._write_raw(data)
            return before - after

    def get_total_questions_asked(self) -> int:
        with self.lock:
            data = self._read_raw()
            return int(data.get("total_questions_asked", 0))


store = PersistentStore()
