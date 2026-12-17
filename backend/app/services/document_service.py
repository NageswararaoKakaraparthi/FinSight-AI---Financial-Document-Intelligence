from datetime import datetime, timezone
from pathlib import Path
import re
import uuid

from app.config import config
from app.models.schemas import DeleteDocumentResponse, DocumentRecord, UploadResponse
from app.rag.chunker import chunk_extracted_pages
from app.rag.vector_store import vector_store
from app.services.storage import store
from app.utils.logger import get_logger
from app.utils.metrics_extractor import extract_financial_metrics
from app.utils.pdf_utils import (
    compute_file_hash,
    detect_document_category,
    extract_pages_from_pdf,
    validate_pdf_bytes,
)

logger = get_logger("document_service")


def _sanitize_filename(filename: str) -> str:
    base = Path(filename).name
    cleaned = re.sub(r"[^a-zA-Z0-9._-]", "_", base)
    return cleaned or "document.pdf"


def process_and_index_pdf(
    filename: str,
    content: bytes,
    document_type: str = "Auto-Detect",
) -> UploadResponse:
    """Validate, deduplicate, extract, chunk, embed, and store a financial PDF."""
    validate_pdf_bytes(filename, content, max_size_mb=config.max_file_size_mb)
    file_hash = compute_file_hash(content)

    existing = store.find_by_hash(file_hash)
    if existing:
        logger.info(f"Duplicate PDF upload prevented: {filename} matches {existing.document_id}")
        return UploadResponse(
            message=f"Document '{existing.filename}' is already indexed (duplicate prevented).",
            duplicate=True,
            document=existing,
        )

    doc_id = uuid.uuid4().hex[:12]
    safe_name = _sanitize_filename(filename)
    stored_path = config.upload_dir / f"{doc_id}_{safe_name}"
    now_iso = datetime.now(timezone.utc).isoformat()

    record = DocumentRecord(
        document_id=doc_id,
        filename=Path(filename).name,
        file_size_bytes=len(content),
        file_hash=file_hash,
        document_type=document_type if document_type != "Auto-Detect" else "Financial Report",
        status="processing",
        uploaded_at=now_iso,
    )
    store.upsert_document(record)

    try:
        stored_path.write_bytes(content)
        pages = extract_pages_from_pdf(stored_path)

        resolved_type = (
            detect_document_category(record.filename, pages)
            if document_type == "Auto-Detect"
            else document_type
        )

        chunks = chunk_extracted_pages(
            pages=pages,
            document_id=doc_id,
            document_name=record.filename,
            document_type=resolved_type,
            file_hash=file_hash,
        )
        if not chunks:
            raise ValueError("Document produced zero indexable text chunks.")

        collection_name, indexed_count = vector_store.add_documents(chunks)
        metrics = extract_financial_metrics(pages, document_id=doc_id, document_name=record.filename)
        store.replace_document_metrics(doc_id, metrics)

        record.document_type = resolved_type
        record.status = "indexed"
        record.page_count = len(pages)
        record.chunk_count = indexed_count
        record.embedding_collection = collection_name
        record.extracted_metrics_count = len(metrics)
        record.error_message = None
        store.upsert_document(record)

        logger.info(
            f"Successfully indexed '{record.filename}' (id={doc_id}, pages={len(pages)}, "
            f"chunks={indexed_count}, metrics={len(metrics)})"
        )
        return UploadResponse(
            message=f"Successfully processed and indexed '{record.filename}'.",
            duplicate=False,
            document=record,
        )
    except Exception as exc:
        logger.error(f"Failed indexing '{filename}' (id={doc_id}): {exc}")
        record.status = "failed"
        record.error_message = str(exc)
        store.upsert_document(record)
        if stored_path.exists():
            stored_path.unlink(missing_ok=True)
        raise


def list_all_documents() -> list[DocumentRecord]:
    return store.list_documents()


def remove_document(document_id: str) -> DeleteDocumentResponse:
    doc = store.get_document(document_id)
    if not doc:
        raise FileNotFoundError(f"Document '{document_id}' not found.")

    deleted_chunks = vector_store.delete_document(
        document_id=document_id,
        collection_name=doc.embedding_collection or None,
    )

    # Remove uploaded PDF file(s) for this document_id
    for candidate in config.upload_dir.glob(f"{document_id}_*"):
        candidate.unlink(missing_ok=True)

    store.delete_document(document_id)
    logger.info(f"Deleted document '{doc.filename}' (id={document_id}, chunks={deleted_chunks})")

    return DeleteDocumentResponse(
        message=f"Deleted '{doc.filename}' and removed {deleted_chunks} vector chunks.",
        document_id=document_id,
        deleted_chunks=deleted_chunks,
    )


def reindex_all_documents() -> dict:
    """Re-chunk and re-embed all stored PDFs into the currently active embedding collection."""
    docs = store.list_documents()
    reindexed = 0
    failed = 0
    for doc in docs:
        matches = list(config.upload_dir.glob(f"{doc.document_id}_*"))
        if not matches:
            continue
        pdf_path = matches[0]
        try:
            pages = extract_pages_from_pdf(pdf_path)
            chunks = chunk_extracted_pages(
                pages=pages,
                document_id=doc.document_id,
                document_name=doc.filename,
                document_type=doc.document_type,
                file_hash=doc.file_hash,
            )
            collection_name, indexed_count = vector_store.add_documents(chunks)
            metrics = extract_financial_metrics(pages, doc.document_id, doc.filename)
            store.replace_document_metrics(doc.document_id, metrics)
            doc.status = "indexed"
            doc.page_count = len(pages)
            doc.chunk_count = indexed_count
            doc.embedding_collection = collection_name
            doc.extracted_metrics_count = len(metrics)
            doc.error_message = None
            store.upsert_document(doc)
            reindexed += 1
        except Exception as exc:
            logger.error(f"Re-index failed for {doc.document_id}: {exc}")
            doc.status = "failed"
            doc.error_message = str(exc)
            store.upsert_document(doc)
            failed += 1
    return {"reindexed": reindexed, "failed": failed}
