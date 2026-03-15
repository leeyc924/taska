# backend/app/schemas/mcp_server.py
import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class McpServerCreate(BaseModel):
    name: str
    registry_id: str | None = None
    config: dict[str, Any] = {}


class McpServerResponse(BaseModel):
    id: uuid.UUID
    name: str
    registry_id: str | None
    config: dict[str, Any]
    installed_at: datetime


class McpSearchResult(BaseModel):
    registry_id: str
    name: str
    description: str
    url: str
