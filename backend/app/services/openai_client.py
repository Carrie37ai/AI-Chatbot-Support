from typing import Any

from openai import AsyncOpenAI

from app.config import Settings


def create_async_openai_client(settings: Settings) -> AsyncOpenAI:
    """Single OpenAI-compatible client (official API or Vocareum / other proxies)."""
    kwargs: dict[str, Any] = {"api_key": settings.openai_api_key or None}
    base = (settings.openai_base_url or "").strip()
    if base:
        kwargs["base_url"] = base.rstrip("/")
    return AsyncOpenAI(**kwargs)
