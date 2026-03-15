import uuid
from datetime import datetime, timezone

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


class AgentSubAgent(SQLModel, table=True):
    __tablename__ = "agentsubagent"
    __table_args__ = (
        UniqueConstraint("parent_agent_id", "sub_agent_id", name="uq_parent_sub"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    parent_agent_id: uuid.UUID = Field(foreign_key="agent.id", index=True)
    sub_agent_id: uuid.UUID = Field(foreign_key="agent.id", index=True)
    max_calls: int = Field(default=10, ge=1, le=100)
    timeout_seconds: int = Field(default=300, ge=1, le=3600)
    condition: str | None = Field(default=None)
    priority: int = Field(default=0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    deleted_at: datetime | None = Field(default=None)
