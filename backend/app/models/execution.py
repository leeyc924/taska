# backend/app/models/execution.py
import enum
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlmodel import SQLModel, Field, Column
from sqlalchemy import JSON


class RunStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    paused = "paused"
    done = "done"
    failed = "failed"


class ExecutionStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    done = "done"
    failed = "failed"
    cancelled = "cancelled"
    skipped = "skipped"


class WorkflowRun(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    workflow_id: uuid.UUID = Field(foreign_key="workflow.id")
    run_number: int
    status: RunStatus = RunStatus.pending
    context: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: datetime | None = None
    finished_at: datetime | None = None


class StepExecution(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    workflow_run_id: uuid.UUID = Field(foreign_key="workflowrun.id")
    step_id: uuid.UUID = Field(foreign_key="step.id")
    parent_execution_id: uuid.UUID | None = Field(default=None, foreign_key="stepexecution.id")
    langfuse_trace_id: str | None = None
    status: ExecutionStatus = ExecutionStatus.pending
    retry_count: int = 0
    input_context: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    output_context: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    artifacts: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    token_usage: dict[str, int] = Field(default_factory=dict, sa_column=Column(JSON))
    routing_decision: dict[str, str] | None = Field(default=None, sa_column=Column(JSON))
    quality_score: float | None = None
    score_source: str | None = None  # "manual" | "llm_judge"
    score_details: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    estimated_cost: float | None = None
    duration_ms: int | None = None
    error: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
