# backend/app/routers/tasks.py
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, func

from app.database import get_session
from app.models.project import Project
from app.models.task import Task, TaskStatus
from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse
from app.schemas.common import PaginatedResponse

# Router for project-scoped task endpoints
project_tasks_router = APIRouter(prefix="/api/projects", tags=["tasks"])

# Router for task-specific endpoints
tasks_router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@project_tasks_router.post("/{project_id}/tasks", status_code=201, response_model=TaskResponse)
async def create_task(
    project_id: uuid.UUID,
    body: TaskCreate,
    session: AsyncSession = Depends(get_session),
):
    project = await session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    task = Task(project_id=project_id, **body.model_dump())
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return TaskResponse(**task.model_dump())


@project_tasks_router.get("/{project_id}/tasks", response_model=PaginatedResponse[TaskResponse])
async def list_tasks(
    project_id: uuid.UUID,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: TaskStatus | None = Query(None),
    session: AsyncSession = Depends(get_session),
):
    conditions = [Task.project_id == project_id]
    if status is not None:
        conditions.append(Task.status == status)

    total_result = await session.execute(select(func.count(Task.id)).where(*conditions))
    total = total_result.scalar_one()

    offset = (page - 1) * limit
    result = await session.execute(
        select(Task).where(*conditions).order_by(Task.created_at.desc()).offset(offset).limit(limit)
    )
    tasks = result.scalars().all()

    return PaginatedResponse(
        items=[TaskResponse(**t.model_dump()) for t in tasks],
        total=total,
        page=page,
        limit=limit,
    )


@tasks_router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    task = await session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskResponse(**task.model_dump())


@tasks_router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: uuid.UUID,
    body: TaskUpdate,
    session: AsyncSession = Depends(get_session),
):
    task = await session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    update_data = body.model_dump(exclude_unset=True)
    updated = task.model_copy(update=update_data)
    updated.updated_at = datetime.now(timezone.utc)

    for key, value in {**update_data, "updated_at": updated.updated_at}.items():
        setattr(task, key, value)

    session.add(task)
    await session.commit()
    await session.refresh(task)
    return TaskResponse(**task.model_dump())


@tasks_router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    task = await session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    await session.delete(task)
    await session.commit()
