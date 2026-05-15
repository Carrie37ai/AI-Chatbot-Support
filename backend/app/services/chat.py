import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import Settings
from app.models.chat import ChatMessage, ChatSession
from app.schemas.document import SourceReference
from app.services.chroma_store import ChromaStore
from app.services.embedding import EmbeddingService
from app.services.rag import RAGService


def _sources_to_json(sources: list[SourceReference]) -> list[dict]:
    return [s.model_dump(mode="json") for s in sources]


class ChatService:
    def __init__(
        self,
        settings: Settings,
        session: AsyncSession,
        chroma: ChromaStore,
        embeddings: EmbeddingService,
    ) -> None:
        self._session = session
        self._rag = RAGService(settings, chroma, embeddings)

    async def create_session(self, title: str | None) -> ChatSession:
        session = ChatSession(title=title or "New chat")
        self._session.add(session)
        await self._session.commit()
        await self._session.refresh(session)
        return session

    async def list_sessions(self) -> list[ChatSession]:
        q = await self._session.execute(select(ChatSession).order_by(ChatSession.updated_at.desc()))
        return list(q.scalars().all())

    async def get_session(self, session_id: uuid.UUID) -> ChatSession | None:
        q = await self._session.execute(
            select(ChatSession).where(ChatSession.id == session_id).options(selectinload(ChatSession.messages))
        )
        return q.scalar_one_or_none()

    async def append_user_and_assistant(
        self,
        session_id: uuid.UUID,
        user_content: str,
    ) -> tuple[ChatMessage, ChatMessage]:
        chat_session = await self._session.get(ChatSession, session_id)
        if not chat_session:
            raise ValueError("Session not found")

        user_msg = ChatMessage(session_id=session_id, role="user", content=user_content, sources=None)
        self._session.add(user_msg)
        await self._session.flush()

        prior = await self._session.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id, ChatMessage.id != user_msg.id)
            .order_by(ChatMessage.created_at.asc())
        )
        history_messages = list(prior.scalars().all())
        history: list[dict[str, str]] = [{"role": m.role, "content": m.content} for m in history_messages]

        answer, sources = await self._rag.answer(user_content, history)
        assistant_msg = ChatMessage(
            session_id=session_id,
            role="assistant",
            content=answer,
            sources=_sources_to_json(sources) if sources else None,
        )
        self._session.add(assistant_msg)

        if chat_session.title == "New chat" and user_content.strip():
            chat_session.title = user_content.strip()[:80] + ("…" if len(user_content.strip()) > 80 else "")

        chat_session.updated_at = datetime.now(timezone.utc)
        await self._session.commit()
        await self._session.refresh(user_msg)
        await self._session.refresh(assistant_msg)
        return user_msg, assistant_msg
