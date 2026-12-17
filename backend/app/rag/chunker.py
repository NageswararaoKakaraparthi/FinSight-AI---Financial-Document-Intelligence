from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import config
from app.utils.logger import get_logger
from app.utils.pdf_utils import ExtractedPage

logger = get_logger("chunker")


def chunk_extracted_pages(
    pages: list[ExtractedPage],
    document_id: str,
    document_name: str,
    document_type: str,
    file_hash: str,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[Document]:
    """Split extracted PDF pages into overlapping LangChain Documents preserving page-level citations."""
    size = chunk_size or config.runtime.chunk_size
    overlap = chunk_overlap if chunk_overlap is not None else config.runtime.chunk_overlap

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=size,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", ". ", "; ", ", ", " ", ""],
        length_function=len,
    )

    chunks: list[Document] = []
    global_chunk_idx = 0

    for page in pages:
        page_splits = splitter.split_text(page.text)
        for text in page_splits:
            cleaned = text.strip()
            if not cleaned:
                continue
            chunks.append(
                Document(
                    page_content=cleaned,
                    metadata={
                        "document_id": document_id,
                        "document_name": document_name,
                        "document_type": document_type,
                        "file_hash": file_hash,
                        "page_number": page.page_number,
                        "chunk_index": global_chunk_idx,
                    },
                )
            )
            global_chunk_idx += 1

    logger.info(
        f"Chunked {document_name} into {len(chunks)} chunks (chunk_size={size}, overlap={overlap})"
    )
    return chunks
