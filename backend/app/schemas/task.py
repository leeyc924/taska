import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.task import TaskStatus
from app.models.execution import RunStatus


class TaskCreate(BaseModel):
    title: str
    description: str | None = None


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: TaskStatus | None = None


class WorkflowSummary(BaseModel):
    workflow_id: str | None = None
    latest_run_id: str | None = None
    latest_run_status: RunStatus | None = None


class TaskResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    description: str | None
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    workflow_summary: WorkflowSummary = WorkflowSummary()
