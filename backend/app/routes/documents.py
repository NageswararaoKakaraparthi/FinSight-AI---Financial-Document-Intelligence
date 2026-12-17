from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.models.schemas import DeleteDocumentResponse, DocumentListResponse, UploadResponse
from app.services.document_service import (
    list_all_documents,
    process_and_index_pdf,
    reindex_all_documents,
    remove_document,
)
from app.utils.logger import get_logger

logger = get_logger("routes.documents")
router = APIRouter(tags=["Documents"])


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form(default="Auto-Detect"),
) -> UploadResponse:
    try:
        content = await file.read()
        result = process_and_index_pdf(
            filename=file.filename or "uploaded.pdf",
            content=content,
            document_type=document_type,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected error during document upload")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process document: {exc}",
        ) from exc


@router.get("/documents", response_model=DocumentListResponse)
def get_documents() -> DocumentListResponse:
    docs = list_all_documents()
    return DocumentListResponse(documents=docs, total=len(docs))


@router.delete("/documents/{document_id}", response_model=DeleteDocumentResponse)
def delete_document(document_id: str) -> DeleteDocumentResponse:
    try:
        return remove_document(document_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception(f"Error deleting document {document_id}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete document: {exc}",
        ) from exc


@router.post("/documents/reindex")
def trigger_reindex() -> dict:
    try:
        return reindex_all_documents()
    except Exception as exc:
        logger.exception("Error re-indexing documents")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to re-index documents: {exc}",
        ) from exc
