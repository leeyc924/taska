"""Tests for the stats API."""

import uuid
from datetime import datetime, timezone

import pytest

from app.models.execution import StepExecution, ExecutionStatus, WorkflowRun, RunStatus
from app.models.workflow import Workflow, Step
from app.models.task import Task, TaskStatus
from app.models.project import Project


async def test_tokens_today_empty(client):
    resp = await client.get("/api/stats/tokens-today")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_input_tokens"] == 0
    assert data["total_output_tokens"] == 0
    assert data["estimated_cost"] == 0


async def test_tokens_today_with_executions(client, session):
    project = Project(name="test")
    session.add(project)
    await session.flush()

    task = Task(project_id=project.id, title="t1", status=TaskStatus.done)
    session.add(task)
    await session.flush()

    workflow = Workflow(task_id=task.id)
    session.add(workflow)
    await session.flush()

    step = Step(workflow_id=workflow.id, agent_id=uuid.uuid4(), order=0)
    session.add(step)
    await session.flush()

    run = WorkflowRun(
        workflow_id=workflow.id,
        run_number=1,
        status=RunStatus.done,
    )
    session.add(run)
    await session.flush()

    se = StepExecution(
        workflow_run_id=run.id,
        step_id=step.id,
        status=ExecutionStatus.done,
        started_at=datetime.now(timezone.utc),
        token_usage={"input_tokens": 100, "output_tokens": 50},
        estimated_cost=0.005,
    )
    session.add(se)
    await session.commit()

    resp = await client.get("/api/stats/tokens-today")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_input_tokens"] == 100
    assert data["total_output_tokens"] == 50
    assert data["estimated_cost"] == 0.005


async def test_tokens_today_with_missing_fields(client, session):
    """Covers lines where token_usage has no keys and estimated_cost is None."""
    project = Project(name="test2")
    session.add(project)
    await session.flush()

    task = Task(project_id=project.id, title="t2", status=TaskStatus.done)
    session.add(task)
    await session.flush()

    workflow = Workflow(task_id=task.id)
    session.add(workflow)
    await session.flush()

    step = Step(workflow_id=workflow.id, agent_id=uuid.uuid4(), order=0)
    session.add(step)
    await session.flush()

    run = WorkflowRun(
        workflow_id=workflow.id,
        run_number=1,
        status=RunStatus.done,
    )
    session.add(run)
    await session.flush()

    se = StepExecution(
        workflow_run_id=run.id,
        step_id=step.id,
        status=ExecutionStatus.done,
        started_at=datetime.now(timezone.utc),
        token_usage={},
        estimated_cost=None,
    )
    session.add(se)
    await session.commit()

    resp = await client.get("/api/stats/tokens-today")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_input_tokens"] == 0
    assert data["total_output_tokens"] == 0
    assert data["estimated_cost"] == 0
