import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, func

from app.database import get_session
from app.models import (
    WorkflowRun,
    StepExecution,
    RunStatus,
    ExecutionStatus,
    Step,
)
from app.models.workflow import Workflow
from app.models.task import Task, TaskStatus
from app.schemas.execution import (
    WorkflowRunResponse,
    StepExecutionResponse,
    InjectRequest,
)
from app.schemas.common import PaginatedResponse
from app.services.context_manager import ContextManager

router = APIRouter(tags=["workflow-runs"])

# ---------------------------------------------------------------------------
# Engine dependency — lazy-initialised singleton
# ---------------------------------------------------------------------------
_engine_instance = None


def _get_engine():
    global _engine_instance
    if _engine_instance is None:
        from app.database import async_session
        from app.services.workflow_engine import WorkflowEngine

        _engine_instance = WorkflowEngine(session_factory=async_session)
    return _engine_instance


def get_engine():
    return _get_engine()


# ---------------------------------------------------------------------------
# Workflow-run endpoints
# ---------------------------------------------------------------------------


@router.get(
    "/api/workflow-runs",
    response_model=PaginatedResponse[WorkflowRunResponse],
)
async def list_workflow_runs(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
):
    total_result = await session.execute(select(func.count(WorkflowRun.id)))
    total = total_result.scalar_one()

    offset = (page - 1) * limit
    runs_result = await session.execute(
        select(WorkflowRun)
        .order_by(WorkflowRun.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    runs = runs_result.scalars().all()

    items = []
    for run in runs:
        se_result = await session.execute(
            select(StepExecution).where(StepExecution.workflow_run_id == run.id)
        )
        step_execs = se_result.scalars().all()
        items.append(
            WorkflowRunResponse(
                **run.model_dump(),
                step_executions=[
                    StepExecutionResponse(**se.model_dump()) for se in step_execs
                ],
            )
        )

    return PaginatedResponse[WorkflowRunResponse](
        items=items, total=total, page=page, limit=limit
    )


@router.get(
    "/api/workflow-runs/{run_id}",
    response_model=WorkflowRunResponse,
)
async def get_workflow_run(
    run_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
):
    run = await session.get(WorkflowRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Workflow run not found")

    se_result = await session.execute(
        select(StepExecution).where(StepExecution.workflow_run_id == run.id)
    )
    step_execs = se_result.scalars().all()

    return WorkflowRunResponse(
        **run.model_dump(),
        step_executions=[
            StepExecutionResponse(**se.model_dump()) for se in step_execs
        ],
    )


@router.post("/api/workflow-runs/{run_id}/pause")
async def pause_run(
    run_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    engine=Depends(get_engine),
):
    run = await session.get(WorkflowRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Workflow run not found")
    if run.status != RunStatus.running:
        raise HTTPException(
            status_code=409, detail="Run is not in running state"
        )
    engine.request_pause(str(run_id))

    # Sync task status
    workflow = await session.get(Workflow, run.workflow_id)
    if workflow:
        task = await session.get(Task, workflow.task_id)
        if task:
            task.status = TaskStatus.paused
            task.updated_at = datetime.now(timezone.utc)
            session.add(task)
            await session.commit()

    return {"status": "pause_requested"}


@router.post("/api/workflow-runs/{run_id}/resume")
async def resume_run(
    run_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    engine=Depends(get_engine),
):
    run = await session.get(WorkflowRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Workflow run not found")
    if run.status != RunStatus.paused:
        raise HTTPException(
            status_code=409, detail="Run is not in paused state"
        )
    engine.request_resume(str(run_id))

    # Sync task status
    workflow = await session.get(Workflow, run.workflow_id)
    if workflow:
        task = await session.get(Task, workflow.task_id)
        if task:
            task.status = TaskStatus.running
            task.updated_at = datetime.now(timezone.utc)
            session.add(task)
            await session.commit()

    return {"status": "resume_requested"}


@router.post("/api/workflow-runs/{run_id}/stop")
async def stop_run(
    run_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    engine=Depends(get_engine),
):
    run = await session.get(WorkflowRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Workflow run not found")
    if run.status not in (RunStatus.running, RunStatus.paused):
        raise HTTPException(
            status_code=409, detail="Run is not in running or paused state"
        )
    engine.request_stop(str(run_id))
    return {"status": "stop_requested"}


@router.post("/api/workflow-runs/{run_id}/inject")
async def inject_message(
    run_id: uuid.UUID,
    body: InjectRequest,
    session: AsyncSession = Depends(get_session),
):
    run = await session.get(WorkflowRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Workflow run not found")

    # Find the current or next pending step
    se_result = await session.execute(
        select(StepExecution)
        .where(StepExecution.workflow_run_id == run_id)
        .where(
            StepExecution.status.in_(
                [ExecutionStatus.running, ExecutionStatus.pending]
            )
        )
    )
    current_se = se_result.scalars().first()
    at_step = str(current_se.step_id) if current_se else "unknown"

    new_context = ContextManager.inject_message(
        run.context or {}, body.message, at_step
    )
    run.context = new_context
    session.add(run)
    await session.commit()

    return {"status": "message_injected", "at_step": at_step}


# ---------------------------------------------------------------------------
# Step-execution endpoints
# ---------------------------------------------------------------------------


@router.post("/api/step-executions/{execution_id}/retry")
async def retry_step_execution(
    execution_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
):
    se = await session.get(StepExecution, execution_id)
    if not se:
        raise HTTPException(status_code=404, detail="Step execution not found")
    if se.status != ExecutionStatus.failed:
        raise HTTPException(
            status_code=409, detail="Only failed step executions can be retried"
        )

    se.status = ExecutionStatus.pending
    se.retry_count = se.retry_count + 1
    se.error = None
    se.started_at = None
    se.finished_at = None
    se.output_context = None
    se.token_usage = {}
    se.duration_ms = None
    session.add(se)
    await session.commit()
    await session.refresh(se)

    return StepExecutionResponse(**se.model_dump())


@router.post("/api/step-executions/{execution_id}/skip")
async def skip_step_execution(
    execution_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
):
    se = await session.get(StepExecution, execution_id)
    if not se:
        raise HTTPException(status_code=404, detail="Step execution not found")
    if se.status not in (ExecutionStatus.pending, ExecutionStatus.failed):
        raise HTTPException(
            status_code=409,
            detail="Only pending or failed step executions can be skipped",
        )

    se.status = ExecutionStatus.skipped
    se.finished_at = datetime.now(timezone.utc)
    session.add(se)
    await session.commit()
    await session.refresh(se)

    return StepExecutionResponse(**se.model_dump())
