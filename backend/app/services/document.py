import logging
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.models.document import Document
from app.services.chunking import chunk_text
from app.services.chroma_store import ChromaStore
from app.services.embedding import EmbeddingService
from app.services.text_extractor import TextExtractionError, extract_text_from_file

logger = logging.getLogger(__name__)


class DocumentService:
    def __init__(
        self,
        settings: Settings,
        session: AsyncSession,
        chroma: ChromaStore,
        embeddings: EmbeddingService,
    ) -> None:
        self._settings = settings
        self._session = session
        self._chroma = chroma
        self._embeddings = embeddings

    async def ingest_file(self, path: Path, filename: str, content_type: str) -> Document:
        upload_dir = Path(self._settings.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)

        doc = Document(filename=filename, content_type=content_type, status="processing")
        self._session.add(doc)
        await self._session.flush()

        try:
            text = extract_text_from_file(path, content_type, filename)
            chunks = chunk_text(text, self._settings.chunk_size, self._settings.chunk_overlap)
            if not chunks:
                doc.status = "failed"
                doc.error_message = "No extractable text in document."
                await self._session.commit()
                return doc

            embeddings = await self._embeddings.embed_texts(chunks)
            if len(embeddings) != len(chunks):
                raise RuntimeError("Embedding count mismatch with chunks.")
            self._chroma.add_chunks(doc.id, filename, chunks, embeddings)
            doc.status = "indexed"
            doc.chunk_count = len(chunks)
            doc.error_message = None
            logger.info(
                "Indexed %s: %s chars -> %s chunks; Chroma total_chunks=%s",
                filename,
                len(text),
                len(chunks),
                self._chroma.total_chunks(),
            )
        except TextExtractionError as exc:
            logger.warning("Extraction failed for %s: %s", filename, exc)
            doc.status = "failed"
            doc.error_message = str(exc)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Ingest failed for %s", filename)
            doc.status = "failed"
            doc.error_message = str(exc)

        await self._session.commit()
        await self._session.refresh(doc)
        return doc

    async def list_documents(self) -> list[Document]:
        result = await self._session.execute(select(Document).order_by(Document.created_at.desc()))
        return list(result.scalars().all())

    async def get_document(self, document_id: uuid.UUID) -> Document | None:
        return await self._session.get(Document, document_id)

    async def delete_document(self, document_id: uuid.UUID) -> bool:
        doc = await self._session.get(Document, document_id)
        if not doc:
            return False
        self._chroma.delete_document(document_id)
        await self._session.delete(doc)
        await self._session.commit()
        return True
