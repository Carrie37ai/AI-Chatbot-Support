import logging
import uuid
from typing import Any

from app.config import Settings
from app.schemas.document import SourceReference
from app.services.chroma_store import ChromaStore
from app.services.embedding import EmbeddingService
from app.services.openai_client import create_async_openai_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a helpful assistant that answers questions using only the provided context from user documents.
If the answer is not contained in the context, say you do not have enough information in the uploaded documents.
Cite filenames naturally when relevant. Be concise and accurate."""


class RAGService:
    def __init__(self, settings: Settings, chroma: ChromaStore, embeddings: EmbeddingService) -> None:
        self._settings = settings
        self._chroma = chroma
        self._embeddings = embeddings
        self._client = create_async_openai_client(settings)

    async def answer(
        self,
        user_message: str,
        history: list[dict[str, str]],
    ) -> tuple[str, list[SourceReference]]:
        query_embedding = await self._embeddings.embed_query(user_message)
        hits = self._chroma.query(query_embedding, self._settings.rag_top_k)
        logger.info("RAG retrieval: matched %s chunks for query", len(hits))
        context_blocks: list[str] = []
        sources: list[SourceReference] = []
        for h in hits:
            text = h.get("text") or ""
            filename = str(h.get("filename") or "unknown")
            doc_id_raw = h.get("document_id")
            try:
                doc_uuid = uuid.UUID(str(doc_id_raw)) if doc_id_raw else uuid.uuid4()
            except (ValueError, TypeError):
                doc_uuid = uuid.uuid4()
            chunk_index = int(h.get("chunk_index") or 0)
            excerpt = text[:280] + ("…" if len(text) > 280 else "")
            context_blocks.append(f"[{filename} | chunk {chunk_index}]\n{text}")
            sources.append(
                SourceReference(
                    document_id=doc_uuid,
                    filename=filename,
                    chunk_index=chunk_index,
                    excerpt=excerpt,
                )
            )

        context = "\n\n---\n\n".join(context_blocks) if context_blocks else "(No relevant document chunks found.)"

        messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.append(
            {
                "role": "system",
                "content": f"Context from documents:\n{context}",
            }
        )
        for turn in history[-12:]:
            messages.append({"role": turn["role"], "content": turn["content"]})
        messages.append({"role": "user", "content": user_message})

        completion = await self._client.chat.completions.create(
            model=self._settings.openai_chat_model,
            messages=messages,
            temperature=0.2,
        )
        choice = completion.choices[0].message.content or ""
        return choice.strip(), sources
