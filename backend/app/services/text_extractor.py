import logging
from pathlib import Path

from docx import Document as DocxDocument
from pypdf import PdfReader

logger = logging.getLogger(__name__)

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None  # type: ignore[assignment,misc]


class TextExtractionError(Exception):
    pass


def extract_text_from_file(path: Path, content_type: str, filename: str) -> str:
    suffix = path.suffix.lower()
    try:
        if suffix == ".pdf" or "pdf" in content_type:
            return _extract_pdf(path)
        if suffix == ".docx" or "wordprocessingml" in content_type or "officedocument" in content_type:
            return _extract_docx(path)
        if suffix == ".txt" or content_type.startswith("text/"):
            return path.read_text(encoding="utf-8", errors="replace")
    except TextExtractionError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.exception("Failed to extract text from %s", filename)
        raise TextExtractionError(str(exc)) from exc

    raise TextExtractionError(f"Unsupported file type: {filename} ({content_type})")


def _extract_pdf_fitz(path: Path) -> str:
    if not fitz:
        return ""
    doc = fitz.open(path)
    try:
        parts: list[str] = []
        for page in doc:
            parts.append(page.get_text() or "")
        return "\n\n".join(parts).strip()
    finally:
        doc.close()


def _extract_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    parts: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        parts.append(text)
    base = "\n\n".join(parts).strip()

    if base:
        return base

    if fitz:
        fallback = _extract_pdf_fitz(path)
        if fallback.strip():
            logger.info("PDF text recovered with PyMuPDF fallback for %s", path.name)
            return fallback

    return base


def _extract_docx(path: Path) -> str:
    doc = DocxDocument(str(path))
    blocks: list[str] = []
    for p in doc.paragraphs:
        if p.text.strip():
            blocks.append(p.text)
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                blocks.append(" | ".join(cells))
    return "\n".join(blocks).strip()
