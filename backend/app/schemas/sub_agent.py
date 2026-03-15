import uuid

from pydantic import BaseModel, Field


class SubAgentCreate(BaseModel):
    sub_agent_id: uuid.UUID
    max_calls: int = Field(10, ge=1, le=100)
    timeout_seconds: int = Field(300, ge=1, le=3600)
    condition: str | None = None


class SubAgentUpdate(BaseModel):
    max_calls: int | None = Field(None, ge=1, le=100)
    timeout_seconds: int | None = Field(None, ge=1, le=3600)
    condition: str | None = None
    priority: int | None = None


class SubAgentResponse(BaseModel):
    sub_agent_id: uuid.UUID
    sub_agent_name: str
    sub_agent_description: str | None = None
    max_calls: int
    timeout_seconds: int
    condition: str | None
    priority: int


class SubAgentReorder(BaseModel):
    ordered_sub_agent_ids: list[uuid.UUID]
