from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_db_session
from app.services.chroma_store import ChromaStore
from app.services.document import DocumentService
from app.services.embedding import EmbeddingService


def get_chroma(request: Request) -> ChromaStore:
    return request.app.state.chroma


def get_embeddings(request: Request) -> EmbeddingService:
    return request.app.state.embeddings


async def get_document_service(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    chroma: Annotated[ChromaStore, Depends(get_chroma)],
    embeddings: Annotated[EmbeddingService, Depends(get_embeddings)],
) -> DocumentService:
    return DocumentService(settings, db, chroma, embeddings)


DbSession = Annotated[AsyncSession, Depends(get_db_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
DocumentServiceDep = Annotated[DocumentService, Depends(get_document_service)]
