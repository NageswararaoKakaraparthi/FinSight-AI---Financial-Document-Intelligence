import sys
from pathlib import Path
import chromadb
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
SAMPLE_PDF = BACKEND_DIR.parent / "sample_documents" / "Aurora_Cloud_2025_Annual_Report.pdf"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import app.config as config_mod  # noqa: E402
from app.config import config  # noqa: E402
from app.main import app  # noqa: E402
from app.rag.vector_store import vector_store  # noqa: E402
from app.services.storage import PersistentStore  # noqa: E402
import app.services.storage as storage_mod  # noqa: E402
import app.services.document_service as doc_svc_mod  # noqa: E402
import app.services.chat_service as chat_svc_mod  # noqa: E402
import app.services.analytics_service as analytics_svc_mod  # noqa: E402
import app.routes.health as health_route_mod  # noqa: E402
import app.routes.chat as chat_route_mod  # noqa: E402
import app.main as main_mod  # noqa: E402


def test_end_to_end_rag_workflow(tmp_path, monkeypatch):
    assert SAMPLE_PDF.exists(), f"Missing sample PDF at {SAMPLE_PDF}"

    # Isolate uploads, ChromaDB, and JSON store in pytest tmp_path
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
    for mod in (storage_mod, doc_svc_mod, chat_svc_mod, analytics_svc_mod, health_route_mod, chat_route_mod, main_mod):
        monkeypatch.setattr(mod, "store", isolated_store)

    client = TestClient(app)

    # 1. Health check
    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "healthy"

    # 2. Invalid upload validation
    bad_res = client.post(
        "/upload",
        files={"file": ("notes.txt", b"not a pdf", "text/plain")},
    )
    assert bad_res.status_code == 400

    # 3. Upload real financial PDF
    pdf_bytes = SAMPLE_PDF.read_bytes()
    upload_res = client.post(
        "/upload",
        files={"file": (SAMPLE_PDF.name, pdf_bytes, "application/pdf")},
        data={"document_type": "Auto-Detect"},
    )
    assert upload_res.status_code == 201, upload_res.text
    upload_payload = upload_res.json()
    assert upload_payload["duplicate"] is False
    doc = upload_payload["document"]
    doc_id = doc["document_id"]
    assert doc["status"] == "indexed"
    assert doc["page_count"] == 4
    assert doc["chunk_count"] > 0

    # 4. Duplicate upload detection
    dup_res = client.post(
        "/upload",
        files={"file": (SAMPLE_PDF.name, pdf_bytes, "application/pdf")},
    )
    assert dup_res.status_code == 201
    assert dup_res.json()["duplicate"] is True

    # 5. Documents list
    docs_res = client.get("/documents")
    assert docs_res.status_code == 200
    assert any(d["document_id"] == doc_id for d in docs_res.json()["documents"])

    # 6. Analytics & real extracted financial metrics
    analytics_res = client.get("/analytics")
    assert analytics_res.status_code == 200
    analytics = analytics_res.json()
    assert analytics["total_documents"] == 1
    assert analytics["total_chunks"] == doc["chunk_count"]
    assert analytics["has_financial_metrics"] is True
    rev_2025 = next((p for p in analytics["revenue_trends"] if p["period"] == "2025"), None)
    assert rev_2025 is not None and rev_2025["revenue"] == 4820.0

    # 7. Chat retrieval check (relevant financial question)
    chat_res = client.post(
        "/chat",
        json={
            "question": "What was the company's total revenue in 2025 and major liabilities?",
            "session_id": "pytest-session",
            "document_ids": [doc_id],
            "similarity_threshold": 0.2,
        },
    )
    assert chat_res.status_code == 200, chat_res.text
    chat_data = chat_res.json()
    assert chat_data["retrieved_count"] > 0
    assert len(chat_data["sources"]) > 0
    assert any(s["document_name"] == SAMPLE_PDF.name for s in chat_data["sources"])

    # 8. Out-of-scope query with high threshold returns insufficient context
    oos_res = client.post(
        "/chat",
        json={
            "question": "What is the recipe for chocolate soufflé on Mars?",
            "session_id": "pytest-session",
            "document_ids": [doc_id],
            "similarity_threshold": 0.85,
        },
    )
    assert oos_res.status_code == 200
    assert oos_res.json()["insufficient_context"] is True

    # 9. Settings GET & PUT
    s_get = client.get("/settings")
    assert s_get.status_code == 200
    s_put = client.put("/settings", json={"top_k": 6})
    assert s_put.status_code == 200
    assert s_put.json()["top_k"] == 6

    # 10. Delete document & verify cleanup
    del_res = client.delete(f"/documents/{doc_id}")
    assert del_res.status_code == 200
    assert del_res.json()["deleted_chunks"] == doc["chunk_count"]
    assert client.get("/documents").json()["total"] == 0
