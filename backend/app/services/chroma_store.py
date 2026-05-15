import logging
import uuid
from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection

from app.config import Settings

logger = logging.getLogger(__name__)


class ChromaStore:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
        self._collection: Collection = self._client.get_or_create_collection(
            name=settings.chroma_collection,
            metadata={"hnsw:space": "cosine"},
        )

    def total_chunks(self) -> int:
        return int(self._collection.count())

    def add_chunks(
        self,
        document_id: uuid.UUID,
        filename: str,
        chunks: list[str],
        embeddings: list[list[float]],
    ) -> None:
        if not chunks:
            return
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings length mismatch")

        batch_sz = max(1, self._settings.chroma_add_batch_size)
        for start in range(0, len(chunks), batch_sz):
            end = start + batch_sz
            sub_chunks = chunks[start:end]
            sub_emb = embeddings[start:end]
            ids = [f"{document_id}_{start + i}" for i in range(len(sub_chunks))]
            metadatas: list[dict[str, Any]] = [
                {
                    "document_id": str(document_id),
                    "chunk_index": str(start + i),
                    "filename": filename,
                }
                for i in range(len(sub_chunks))
            ]
            try:
                self._collection.add(
                    ids=ids,
                    documents=sub_chunks,
                    embeddings=sub_emb,
                    metadatas=metadatas,
                )
            except IndexError as exc:
                logger.exception("Chroma add failed (batch start=%s)", start)
                raise RuntimeError(
                    "Vector store rejected the batch (internal error). "
                    "Try lowering CHROMA_ADD_BATCH_SIZE or updating Chroma."
                ) from exc

    def query(self, query_embedding: list[float], top_k: int) -> list[dict[str, Any]]:
        result = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        rows: list[dict[str, Any]] = []
        if not result["ids"] or not result["ids"][0]:
            return rows
        for i, chunk_id in enumerate(result["ids"][0]):
            meta = (result["metadatas"] or [[]])[0][i] or {}
            doc_text = (result["documents"] or [[]])[0][i] or ""
            dist = (result["distances"] or [[]])[0][i] if result.get("distances") else None
            raw_idx = meta.get("chunk_index", 0)
            try:
                idx = int(raw_idx) if isinstance(raw_idx, int) else int(float(str(raw_idx)))
            except (TypeError, ValueError):
                idx = 0
            rows.append(
                {
                    "id": chunk_id,
                    "document_id": meta.get("document_id"),
                    "chunk_index": idx,
                    "filename": meta.get("filename", ""),
                    "text": doc_text,
                    "distance": dist,
                }
            )
        return rows

    def delete_document(self, document_id: uuid.UUID) -> None:
        self._collection.delete(where={"document_id": str(document_id)})
