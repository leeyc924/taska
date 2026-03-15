import uuid
from datetime import datetime
from typing import Any, Literal, TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from app.schemas.sub_agent import SubAgentResponse


class AgentCreate(BaseModel):
    name: str
    system_prompt: str
    model: str = "claude-sonnet-4-6"
    mcp_servers: list[Any] = []
    skills: list[str] = []
    tools: list[str] = []
    max_tokens: int = 4096
    temperature: float = 0.7
    can_spawn_sub: bool = False
    max_sub_agents: int = 0
    default_timeout_ms: int = 300000
    prompt_name: str | None = None
    prompt_label: str | None = None
    sub_agent_execution_mode: Literal["autonomous", "sequential", "parallel"] = "autonomous"


class AgentUpdate(BaseModel):
    name: str | None = None
    system_prompt: str | None = None
    model: str | None = None
    mcp_servers: list[Any] | None = None
    skills: list[str] | None = None
    tools: list[str] | None = None
    max_tokens: int | None = None
    temperature: float | None = None
    can_spawn_sub: bool | None = None
    max_sub_agents: int | None = None
    default_timeout_ms: int | None = None
    prompt_name: str | None = None
    prompt_label: str | None = None
    sub_agent_execution_mode: Literal["autonomous", "sequential", "parallel"] | None = None


class AgentResponse(BaseModel):
    id: uuid.UUID
    name: str
    system_prompt: str
    model: str
    mcp_servers: list[Any]
    skills: list[str]
    tools: list[str]
    max_tokens: int
    temperature: float
    can_spawn_sub: bool
    max_sub_agents: int
    default_timeout_ms: int
    prompt_name: str | None
    prompt_label: str | None
    sub_agent_execution_mode: Literal["autonomous", "sequential", "parallel"]
    created_at: datetime
    updated_at: datetime
    sub_agents: list[Any] = []
