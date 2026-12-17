from typing import Any, Optional
import chromadb
from langchain_core.documents import Document

from app.config import config
from app.rag.embeddings import get_active_collection_name, get_embedding_model
from app.utils.logger import get_logger

logger = get_logger("vector_store")


class ChromaVectorStore:
    """Persistent ChromaDB vector store using cosine similarity and LangChain embeddings."""

    def __init__(self) -> None:
        self.client = chromadb.PersistentClient(path=str(config.chroma_dir))

    def _get_collection(self, collection_name: Optional[str] = None):
        name = collection_name or get_active_collection_name()
        return self.client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_documents(self, docs: list[Document], collection_name: Optional[str] = None) -> tuple[str, int]:
        if not docs:
            return get_active_collection_name(), 0

        target_collection = collection_name or get_active_collection_name()
        collection = self._get_collection(target_collection)
        embedder = get_embedding_model()

        texts = [d.page_content for d in docs]
        metadatas = [d.metadata for d in docs]
        ids = [
            f"{d.metadata['document_id']}_p{d.metadata['page_number']}_c{d.metadata['chunk_index']}"
            for d in docs
        ]

        # Batch embeddings to handle large financial PDFs reliably
        batch_size = 64
        total_added = 0
        for start in range(0, len(texts), batch_size):
            end = start + batch_size
            batch_texts = texts[start:end]
            batch_metas = metadatas[start:end]
            batch_ids = ids[start:end]
            batch_vectors = embedder.embed_documents(batch_texts)
            collection.upsert(
                ids=batch_ids,
                documents=batch_texts,
                metadatas=batch_metas,
                embeddings=batch_vectors,
            )
            total_added += len(batch_texts)

        logger.info(f"Indexed {total_added} chunks into ChromaDB collection '{target_collection}'")
        return target_collection, total_added

    def similarity_search(
        self,
        query: str,
        top_k: int,
        similarity_threshold: float,
        document_ids: Optional[list[str]] = None,
        collection_name: Optional[str] = None,
    ) -> list[tuple[Document, float]]:
        target_collection = collection_name or get_active_collection_name()
        collection = self._get_collection(target_collection)
        count = collection.count()
        if count == 0:
            return []

        embedder = get_embedding_model()
        query_vector = embedder.embed_query(query)

        where_filter: Optional[dict[str, Any]] = None
        if document_ids:
            if len(document_ids) == 1:
                where_filter = {"document_id": document_ids[0]}
            else:
                where_filter = {"document_id": {"$in": document_ids}}

        n_results = min(top_k, count)
        results = collection.query(
            query_embeddings=[query_vector],
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        docs_out: list[tuple[Document, float]] = []
        raw_docs = (results.get("documents") or [[]])[0]
        raw_metas = (results.get("metadatas") or [[]])[0]
        raw_dists = (results.get("distances") or [[]])[0]

        for text, meta, dist in zip(raw_docs, raw_metas, raw_dists):
            # Chroma cosine distance is in [0, 2]; similarity = 1 - distance
            similarity = max(0.0, min(1.0, 1.0 - float(dist)))
            if similarity >= similarity_threshold:
                docs_out.append((Document(page_content=text, metadata=meta or {}), round(similarity, 4)))

        docs_out.sort(key=lambda item: item[1], reverse=True)
        return docs_out

    def delete_document(self, document_id: str, collection_name: Optional[str] = None) -> int:
        names = [collection_name] if collection_name else [c.name for c in self.client.list_collections()]
        deleted = 0
        for name in names:
            if not name:
                continue
            try:
                col = self.client.get_collection(name=name)
                existing = col.get(where={"document_id": document_id}, include=[])
                ids = existing.get("ids") or []
                if ids:
                    col.delete(ids=ids)
                    deleted += len(ids)
            except Exception as exc:
                logger.warning(f"Could not delete document {document_id} from collection {name}: {exc}")
        logger.info(f"Removed {deleted} chunks for document_id={document_id} from ChromaDB")
        return deleted

    def count_chunks(self, collection_name: Optional[str] = None) -> int:
        try:
            col = self._get_collection(collection_name)
            return col.count()
        except Exception:
            return 0


vector_store = ChromaVectorStore()
