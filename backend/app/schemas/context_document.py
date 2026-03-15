import uuid
from datetime import datetime

from pydantic import BaseModel


class ContextDocumentCreate(BaseModel):
    name: str
    content: str
    tags: list[str] = []


class ContextDocumentUpdate(BaseModel):
    name: str | None = None
    content: str | None = None
    tags: list[str] | None = None


class ContextDocumentResponse(BaseModel):
    id: uuid.UUID
    name: str
    content: str
    tags: list[str]
    created_at: datetime
    updated_at: datetime
