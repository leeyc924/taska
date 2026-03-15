import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.execution import ExecutionStatus, RunStatus


class WorkflowRunResponse(BaseModel):
    id: uuid.UUID
    workflow_id: uuid.UUID
    run_number: int
    status: RunStatus
    context: dict[str, Any]
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    step_executions: list["StepExecutionResponse"] = []


class StepExecutionResponse(BaseModel):
    id: uuid.UUID
    workflow_run_id: uuid.UUID
    step_id: uuid.UUID
    parent_execution_id: uuid.UUID | None
    langfuse_trace_id: str | None
    status: ExecutionStatus
    retry_count: int
    input_context: dict[str, Any] | None
    output_context: dict[str, Any] | None
    artifacts: list[str]
    token_usage: dict[str, int]
    routing_decision: dict[str, str] | None = None
    quality_score: float | None = None
    score_source: str | None = None
    score_details: dict[str, Any] | None = None
    estimated_cost: float | None
    duration_ms: int | None
    error: str | None
    started_at: datetime | None
    finished_at: datetime | None


class InjectRequest(BaseModel):
    message: str


class ScoreRequest(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    source: str = "manual"


class AutoScoreResponse(BaseModel):
    score: float
    source: str = "llm_judge"
    details: dict[str, Any]


class RunFromStepRequest(BaseModel):
    step_order: int
    context_snapshot: dict[str, Any] = {}
