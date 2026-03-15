# backend/app/models/mcp_server.py
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON
from sqlmodel import Column, Field, SQLModel


class McpServer(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str
    registry_id: str | None = None
    config: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    installed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
