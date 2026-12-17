import sys
from pathlib import Path
import chromadb
from streamlit.testing.v1 import AppTest

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
STREAMLIT_FILE = ROOT_DIR / "streamlit_app.py"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import app.config as config_mod  # noqa: E402
from app.config import config  # noqa: E402
from app.rag.vector_store import vector_store  # noqa: E402
from app.services.storage import PersistentStore  # noqa: E402
import app.services.storage as storage_mod  # noqa: E402
import app.services.document_service as doc_svc_mod  # noqa: E402
import app.services.chat_service as chat_svc_mod  # noqa: E402
import app.services.analytics_service as analytics_svc_mod  # noqa: E402


def test_streamlit_multipage_navigation_and_sample_rag(tmp_path, monkeypatch):
    assert STREAMLIT_FILE.exists(), f"Missing {STREAMLIT_FILE}"

    test_uploads = tmp_path / "uploads"
    test_chroma = tmp_path / "chroma_db"
    test_store_path = tmp_path / "data" / "store.json"
    test_uploads.mkdir(parents=True, exist_ok=True)
    test_chroma.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(config_mod, "ENV_PATH", tmp_path / ".env")
    monkeypatch.setattr(config_mod, "ROOT_ENV_PATH", tmp_path / ".root.env")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr(config.runtime, "embedding_provider", "local")
    monkeypatch.setattr(config, "upload_dir", test_uploads)
    monkeypatch.setattr(config, "chroma_dir", test_chroma)
    monkeypatch.setattr(config, "settings_file", tmp_path / "data" / "settings.json")
    monkeypatch.setattr(vector_store, "client", chromadb.PersistentClient(path=str(test_chroma)))

    isolated_store = PersistentStore(store_path=test_store_path)
    for mod in (storage_mod, doc_svc_mod, chat_svc_mod, analytics_svc_mod):
        monkeypatch.setattr(mod, "store", isolated_store)

    at = AppTest.from_file(str(STREAMLIT_FILE), default_timeout=60)
    at.run()
    assert not at.exception

    # Load sample financial PDFs via Dashboard button
    load_btns = [b for b in at.button if "Load Sample Financial PDFs" in b.label]
    assert len(load_btns) == 1
    load_btns[0].click().run()
    assert not at.exception
    assert len(isolated_store.list_documents()) == 5

    # Navigate across all 5 pages
    for page_name in (
        "Document Library",
        "AI Financial Assistant",
        "Financial Insights",
        "Settings",
        "Dashboard",
    ):
        at.sidebar.radio[0].set_value(page_name).run()
        assert not at.exception

    # Ask a sample question in AI Financial Assistant
    at.sidebar.radio[0].set_value("AI Financial Assistant").run()
    sample_btn = [b for b in at.button if "total revenue in 2025" in b.label][0]
    sample_btn.click().run()
    assert not at.exception
    turns = isolated_store.list_chat_turns(session_id="default")
    assert len(turns) == 1
    assert len(turns[0].sources) > 0
