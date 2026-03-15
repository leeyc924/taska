# backend/app/routers/projects.py
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, func

from app.database import get_session
from app.models.project import Project
from app.models.task import Task, TaskStatus
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse
from app.schemas.common import PaginatedResponse

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("", status_code=201, response_model=ProjectResponse)
async def create_project(body: ProjectCreate, session: AsyncSession = Depends(get_session)):
    project = Project(**body.model_dump())
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return ProjectResponse(**project.model_dump(), task_count=0, running_count=0)


@router.get("", response_model=PaginatedResponse[ProjectResponse])
async def list_projects(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    sort: str = Query("created_at:desc"),
    session: AsyncSession = Depends(get_session),
):
    offset = (page - 1) * limit
    total_result = await session.execute(select(func.count(Project.id)))
    total = total_result.scalar_one()

    # Parse sort parameter (field:direction)
    sort_field, sort_dir = sort.split(":") if ":" in sort else (sort, "desc")
    column = getattr(Project, sort_field, Project.created_at)
    order = column.desc() if sort_dir == "desc" else column.asc()

    result = await session.execute(
        select(Project).order_by(order).offset(offset).limit(limit)
    )
    projects = result.scalars().all()

    items = []
    for p in projects:
        task_result = await session.execute(
            select(func.count(Task.id)).where(Task.project_id == p.id)
        )
        task_count = task_result.scalar_one()
        running_result = await session.execute(
            select(func.count(Task.id)).where(Task.project_id == p.id, Task.status == TaskStatus.running)
        )
        running_count = running_result.scalar_one()
        items.append(ProjectResponse(**p.model_dump(), task_count=task_count, running_count=running_count))

    return PaginatedResponse(items=items, total=total, page=page, limit=limit)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    project = await session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectResponse(**project.model_dump(), task_count=0, running_count=0)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: uuid.UUID, body: ProjectUpdate, session: AsyncSession = Depends(get_session)
):
    project = await session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    update_data = body.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(project, key, value)
    project.updated_at = datetime.now(timezone.utc)
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return ProjectResponse(**project.model_dump(), task_count=0, running_count=0)


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    project = await session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    await session.delete(project)
    await session.commit()
