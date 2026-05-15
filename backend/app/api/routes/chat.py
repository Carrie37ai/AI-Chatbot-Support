import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import SettingsDep, get_chroma, get_db_session, get_embeddings
from app.models.chat import ChatMessage
from app.schemas.chat import (
    ChatMessageCreate,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionResponse,
    ChatTurnResponse,
)
from app.schemas.document import SourceReference
from app.services.chat import ChatService
from app.services.chroma_store import ChromaStore
from app.services.embedding import EmbeddingService

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _message_response(msg: ChatMessage) -> ChatMessageResponse:
    sources = None
    if msg.sources:
        sources = [SourceReference.model_validate(s) for s in msg.sources]
    return ChatMessageResponse(
        id=msg.id,
        session_id=msg.session_id,
        role=msg.role,
        content=msg.content,
        sources=sources,
        created_at=msg.created_at,
    )


async def get_chat_service(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    settings: SettingsDep,
    chroma: Annotated[ChromaStore, Depends(get_chroma)],
    embeddings: Annotated[EmbeddingService, Depends(get_embeddings)],
) -> ChatService:
    return ChatService(settings, db, chroma, embeddings)


@router.post("/sessions", response_model=ChatSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    body: ChatSessionCreate,
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> ChatSessionResponse:
    session = await service.create_session(body.title)
    return ChatSessionResponse.model_validate(session)


@router.get("/sessions", response_model=list[ChatSessionResponse])
async def list_sessions(
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> list[ChatSessionResponse]:
    sessions = await service.list_sessions()
    return [ChatSessionResponse.model_validate(s) for s in sessions]


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageResponse])
async def list_messages(
    session_id: uuid.UUID,
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> list[ChatMessageResponse]:
    session = await service.get_session(session_id)
    if not session:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Session not found.")
    ordered = sorted(session.messages, key=lambda m: m.created_at)
    return [_message_response(m) for m in ordered]


@router.post("/sessions/{session_id}/messages", response_model=ChatTurnResponse)
async def send_message(
    session_id: uuid.UUID,
    body: ChatMessageCreate,
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> ChatTurnResponse:
    try:
        user_msg, assistant_msg = await service.append_user_and_assistant(session_id, body.content)
    except ValueError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Session not found.") from None
    return ChatTurnResponse(
        user_message=_message_response(user_msg),
        assistant_message=_message_response(assistant_msg),
    )
