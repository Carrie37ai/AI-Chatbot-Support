import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    id: uuid.UUID
    filename: str
    status: str
    chunk_count: int = 0
    error_message: str | None = None


class DocumentListItem(BaseModel):
    id: uuid.UUID
    filename: str
    content_type: str
    status: str
    chunk_count: int
    created_at: datetime
    error_message: str | None = None

    model_config = {"from_attributes": True}


class SourceReference(BaseModel):
    document_id: uuid.UUID
    filename: str
    chunk_index: int
    excerpt: str = Field(description="Short preview of the matched chunk")
