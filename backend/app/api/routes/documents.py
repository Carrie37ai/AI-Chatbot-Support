import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.api.deps import DocumentServiceDep, SettingsDep
from app.schemas.document import DocumentListItem, DocumentUploadResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["documents"])

ALLOWED_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
}


@router.post("", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    settings: SettingsDep,
    service: DocumentServiceDep,
    file: UploadFile = File(...),
) -> DocumentUploadResponse:
    if not file.filename:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Filename is required.")
    content_type = file.content_type or ""
    suffix = Path(file.filename).suffix.lower()
    if content_type not in ALLOWED_TYPES and suffix not in {".pdf", ".docx", ".txt"}:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Use PDF, DOCX, or TXT.",
        )

    upload_root = Path(settings.upload_dir)
    upload_root.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename).name
    tmp_path = upload_root / f"{uuid.uuid4().hex}_{safe_name}"

    try:
        data = await file.read()
        if len(data) > 25 * 1024 * 1024:
            raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large (max 25MB).")
        tmp_path.write_bytes(data)
        doc = await service.ingest_file(tmp_path, safe_name, content_type or "application/octet-stream")
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                logger.warning("Could not remove temp file %s", tmp_path)

    return DocumentUploadResponse(
        id=doc.id,
        filename=doc.filename,
        status=doc.status,
        chunk_count=doc.chunk_count,
        error_message=doc.error_message,
    )


@router.get("", response_model=list[DocumentListItem])
async def list_documents(service: DocumentServiceDep) -> list[DocumentListItem]:
    docs = await service.list_documents()
    return [DocumentListItem.model_validate(d) for d in docs]


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_document(document_id: uuid.UUID, service: DocumentServiceDep) -> None:
    ok = await service.delete_document(document_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Document not found.")
