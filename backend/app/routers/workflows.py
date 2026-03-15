# backend/app/routers/workflows.py
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, func

from app.database import get_session
from app.models.task import Task
from app.models.workflow import Workflow, Step
from app.models.execution import WorkflowRun, StepExecution, RunStatus, ExecutionStatus
from app.schemas.workflow import WorkflowCreate, WorkflowUpdate, WorkflowResponse, StepResponse
from app.schemas.execution import WorkflowRunResponse, StepExecutionResponse, RunFromStepRequest

# Router for task-scoped workflow creation
task_workflows_router = APIRouter(prefix="/api/tasks", tags=["workflows"])

# Router for workflow-specific endpoints
workflows_router = APIRouter(prefix="/api/workflows", tags=["workflows"])


async def _build_workflow_response(workflow: Workflow, session: AsyncSession) -> WorkflowResponse:
    result = await session.execute(
        select(Step).where(Step.workflow_id == workflow.id).order_by(Step.order)
    )
    steps = result.scalars().all()
    return WorkflowResponse(
        **workflow.model_dump(),
        steps=[StepResponse(**s.model_dump()) for s in steps],
    )


@task_workflows_router.post("/{task_id}/workflow", status_code=201, response_model=WorkflowResponse)
async def create_workflow(
    task_id: uuid.UUID,
    body: WorkflowCreate,
    session: AsyncSession = Depends(get_session),
):
    task = await session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    existing = await session.execute(select(Workflow).where(Workflow.task_id == task_id))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="Workflow already exists for this task")

    workflow = Workflow(task_id=task_id)
    session.add(workflow)
    await session.flush()  # Get workflow.id before creating steps

    steps = [
        Step(workflow_id=workflow.id, agent_id=s.agent_id, order=s.order, timeout_ms=s.timeout_ms)
        for s in body.steps
    ]
    for step in steps:
        session.add(step)

    await session.commit()
    await session.refresh(workflow)

    return await _build_workflow_response(workflow, session)


@task_workflows_router.get("/{task_id}/workflow", response_model=WorkflowResponse)
async def get_task_workflow(task_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    task = await session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    result = await session.execute(select(Workflow).where(Workflow.task_id == task_id))
    workflow = result.scalar_one_or_none()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found for this task")

    return await _build_workflow_response(workflow, session)


@workflows_router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(workflow_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    workflow = await session.get(Workflow, workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return await _build_workflow_response(workflow, session)


@workflows_router.put("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: uuid.UUID,
    body: WorkflowUpdate,
    session: AsyncSession = Depends(get_session),
):
    workflow = await session.get(Workflow, workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    # Delete existing steps
    existing_steps_result = await session.execute(
        select(Step).where(Step.workflow_id == workflow_id)
    )
    existing_steps = existing_steps_result.scalars().all()
    for step in existing_steps:
        await session.delete(step)

    # Create new steps
    new_steps = [
        Step(workflow_id=workflow_id, agent_id=s.agent_id, order=s.order, timeout_ms=s.timeout_ms)
        for s in body.steps
    ]
    for step in new_steps:
        session.add(step)

    workflow.updated_at = datetime.now(timezone.utc)
    session.add(workflow)
    await session.commit()
    await session.refresh(workflow)

    return await _build_workflow_response(workflow, session)


@workflows_router.get("/{workflow_id}/runs", response_model=list[WorkflowRunResponse])
async def list_workflow_runs(workflow_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    workflow = await session.get(Workflow, workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    runs_result = await session.execute(
        select(WorkflowRun)
        .where(WorkflowRun.workflow_id == workflow_id)
        .order_by(WorkflowRun.run_number.desc())
    )
    runs = runs_result.scalars().all()

    response_runs = []
    for run in runs:
        se_result = await session.execute(
            select(StepExecution).where(StepExecution.workflow_run_id == run.id)
        )
        step_executions = se_result.scalars().all()
        response_runs.append(
            WorkflowRunResponse(
                **run.model_dump(),
                step_executions=[StepExecutionResponse(**se.model_dump()) for se in step_executions],
            )
        )

    return response_runs


@workflows_router.post("/{workflow_id}/run", status_code=201, response_model=WorkflowRunResponse)
async def run_workflow(workflow_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    workflow = await session.get(Workflow, workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    # Check for concurrent running runs
    running_check = await session.execute(
        select(WorkflowRun).where(
            WorkflowRun.workflow_id == workflow_id,
            WorkflowRun.status == RunStatus.running,
        )
    )
    if running_check.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="A run is already in progress for this workflow")

    # Compute run_number
    max_run_result = await session.execute(
        select(func.max(WorkflowRun.run_number)).where(WorkflowRun.workflow_id == workflow_id)
    )
    max_run_number = max_run_result.scalar_one() or 0
    run_number = max_run_number + 1

    # Get the task description for context initialization
    task = await session.get(Task, workflow.task_id)
    task_input = task.description if task and task.description else ""

    initial_context = {
        "task_input": task_input,
        "step_results": {},
        "shared_data": {},
        "injected": [],
        "messages": [],
    }

    workflow_run = WorkflowRun(
        workflow_id=workflow_id,
        run_number=run_number,
        status=RunStatus.pending,
        context=initial_context,
    )
    session.add(workflow_run)
    await session.flush()  # Get workflow_run.id

    # Get steps sorted by order to create step executions
    steps_result = await session.execute(
        select(Step).where(Step.workflow_id == workflow_id).order_by(Step.order)
    )
    steps = steps_result.scalars().all()

    step_executions = [
        StepExecution(
            workflow_run_id=workflow_run.id,
            step_id=step.id,
            status=ExecutionStatus.pending,
        )
        for step in steps
    ]
    for se in step_executions:
        session.add(se)

    await session.commit()
    await session.refresh(workflow_run)

    # Reload step executions after commit
    se_result = await session.execute(
        select(StepExecution).where(StepExecution.workflow_run_id == workflow_run.id)
    )
    loaded_step_executions = se_result.scalars().all()

    return WorkflowRunResponse(
        **workflow_run.model_dump(),
        step_executions=[StepExecutionResponse(**se.model_dump()) for se in loaded_step_executions],
    )


@workflows_router.post("/{workflow_id}/run-from-step", status_code=201, response_model=WorkflowRunResponse)
async def run_from_step(
    workflow_id: uuid.UUID,
    body: RunFromStepRequest,
    session: AsyncSession = Depends(get_session),
):
    workflow = await session.get(Workflow, workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    # Compute run_number
    max_run_result = await session.execute(
        select(func.max(WorkflowRun.run_number)).where(WorkflowRun.workflow_id == workflow_id)
    )
    max_run_number = max_run_result.scalar_one() or 0
    run_number = max_run_number + 1

    workflow_run = WorkflowRun(
        workflow_id=workflow_id,
        run_number=run_number,
        status=RunStatus.pending,
        context=body.context_snapshot,
    )
    session.add(workflow_run)
    await session.flush()

    # Get only steps with order >= step_order
    steps_result = await session.execute(
        select(Step)
        .where(Step.workflow_id == workflow_id, Step.order >= body.step_order)
        .order_by(Step.order)
    )
    steps = steps_result.scalars().all()

    for step in steps:
        session.add(
            StepExecution(
                workflow_run_id=workflow_run.id,
                step_id=step.id,
                status=ExecutionStatus.pending,
            )
        )

    await session.commit()
    await session.refresh(workflow_run)

    se_result = await session.execute(
        select(StepExecution).where(StepExecution.workflow_run_id == workflow_run.id)
    )
    loaded_step_executions = se_result.scalars().all()

    return WorkflowRunResponse(
        **workflow_run.model_dump(),
        step_executions=[StepExecutionResponse(**se.model_dump()) for se in loaded_step_executions],
    )
