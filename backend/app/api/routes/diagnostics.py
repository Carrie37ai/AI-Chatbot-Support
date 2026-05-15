from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_chroma
from app.database import get_db_session
from app.models.document import Document
from app.services.chroma_store import ChromaStore

router = APIRouter(prefix="/api/diagnostics", tags=["diagnostics"])


@router.get("/rag")
async def rag_diagnostics(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    chroma: Annotated[ChromaStore, Depends(get_chroma)],
) -> dict:
    """Compare Postgres indexed chunk totals vs Chroma row count (detect drift)."""
    stmt = select(func.coalesce(func.sum(Document.chunk_count), 0)).where(Document.status == "indexed")
    pg_chunks = int(await db.scalar(stmt) or 0)
    indexed_docs = int(
        await db.scalar(select(func.count()).select_from(Document).where(Document.status == "indexed")) or 0
    )

    try:
        chroma_chunks = chroma.total_chunks()
        chroma_ok = True
    except Exception as exc:  # noqa: BLE001
        chroma_chunks = -1
        chroma_ok = False
        err = str(exc)
    else:
        err = ""

    drift = chroma_ok and pg_chunks != chroma_chunks

    return {
        "postgres_indexed_documents": indexed_docs,
        "postgres_indexed_chunk_total": pg_chunks,
        "chroma_chunk_rows": chroma_chunks,
        "chroma_reachable": chroma_ok,
        "chroma_error": err if not chroma_ok else None,
        "possible_index_drift": drift,
        "hint": (
            "Postgres and Chroma counts differ — vectors may be missing (reset Chroma volume or "
            "wrong CHROMA_HOST). Re-upload documents."
            if drift
            else None
        ),
    }
