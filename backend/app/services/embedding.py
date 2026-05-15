import logging

from openai import APIError

from app.config import Settings
from app.services.openai_client import create_async_openai_client

logger = logging.getLogger(__name__)


def _embeddings_from_response(response: object) -> list[list[float]]:
    """Extract vectors in input order (handles proxies that omit or reorder `index`)."""
    data = getattr(response, "data", None) or []
    if not data:
        return []
    first = data[0]
    if hasattr(first, "index"):
        ordered = sorted(data, key=lambda d: int(d.index))
    else:
        ordered = list(data)
    return [item.embedding for item in ordered]


class EmbeddingService:
    def __init__(self, settings: Settings) -> None:
        self._client = create_async_openai_client(settings)
        self._model = settings.openai_embedding_model
        self._batch_size = max(1, settings.openai_embedding_batch_size)

    async def _embed_one(self, text: str) -> list[float]:
        response = await self._client.embeddings.create(model=self._model, input=text)
        vecs = _embeddings_from_response(response)
        if len(vecs) != 1:
            raise RuntimeError(
                f"Embedding API returned {len(vecs)} vectors for a single input (expected 1). "
                "Check OPENAI_BASE_URL / embedding model support."
            )
        return vecs[0]

    async def _embed_batch_try(self, texts: list[str]) -> list[list[float]]:
        if len(texts) == 1:
            v = await self._embed_one(texts[0])
            return [v]
        response = await self._client.embeddings.create(model=self._model, input=texts)
        vecs = _embeddings_from_response(response)
        if len(vecs) != len(texts):
            raise RuntimeError(
                f"Embedding batch mismatch: got {len(vecs)} vectors for {len(texts)} inputs."
            )
        return vecs

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        out: list[list[float]] = []
        for i in range(0, len(texts), self._batch_size):
            batch = texts[i : i + self._batch_size]
            try:
                out.extend(await self._embed_batch_try(batch))
            except (IndexError, RuntimeError, ValueError, APIError) as exc:
                logger.warning(
                    "Batch embedding failed (%s), falling back to one-by-one for %s strings",
                    exc,
                    len(batch),
                )
                for t in batch:
                    out.append(await self._embed_one(t))
        return out

    async def embed_query(self, query: str) -> list[float]:
        vectors = await self.embed_texts([query])
        if not vectors:
            raise RuntimeError("Embedding API returned no vector for the query.")
        return vectors[0]
