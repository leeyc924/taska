import uuid
from datetime import datetime

from pydantic import BaseModel


class StepCreate(BaseModel):
    agent_id: uuid.UUID
    order: int
    timeout_ms: int | None = None


class StepResponse(BaseModel):
    id: uuid.UUID
    agent_id: uuid.UUID
    order: int
    timeout_ms: int | None
    created_at: datetime


class WorkflowCreate(BaseModel):
    steps: list[StepCreate]


class WorkflowUpdate(BaseModel):
    steps: list[StepCreate]


class WorkflowResponse(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    steps: list[StepResponse] = []
    created_at: datetime
    updated_at: datetime
