# backend/app/models/agent.py
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlmodel import SQLModel, Field, Column
from sqlalchemy import JSON


class Agent(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str
    system_prompt: str
    model: str
    mcp_servers: list[Any] = Field(default_factory=list, sa_column=Column(JSON))
    skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    tools: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    max_tokens: int = 4096
    temperature: float = 0.7
    can_spawn_sub: bool = False
    max_sub_agents: int = 0
    default_timeout_ms: int = 300000
    prompt_name: str | None = None
    prompt_label: str | None = None
    sub_agent_execution_mode: str = Field(default="autonomous")
    deleted_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
