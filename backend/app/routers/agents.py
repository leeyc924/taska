# backend/app/routers/agents.py
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, func

from app.database import get_session
from app.models.agent import Agent
from app.models.agent_sub_agent import AgentSubAgent
from app.schemas.agent import AgentCreate, AgentUpdate, AgentResponse
from app.schemas.common import PaginatedResponse
from app.schemas.sub_agent import SubAgentResponse

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.post("", status_code=201, response_model=AgentResponse)
async def create_agent(body: AgentCreate, session: AsyncSession = Depends(get_session)):
    agent = Agent(**body.model_dump())
    session.add(agent)
    await session.commit()
    await session.refresh(agent)
    return AgentResponse(**agent.model_dump())


@router.get("", response_model=PaginatedResponse[AgentResponse])
async def list_agents(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
):
    condition = Agent.deleted_at == None  # noqa: E711

    total_result = await session.execute(select(func.count(Agent.id)).where(condition))
    total = total_result.scalar_one()

    offset = (page - 1) * limit
    result = await session.execute(
        select(Agent).where(condition).order_by(Agent.created_at.desc()).offset(offset).limit(limit)
    )
    agents = result.scalars().all()

    return PaginatedResponse(
        items=[AgentResponse(**a.model_dump()) for a in agents],
        total=total,
        page=page,
        limit=limit,
    )


async def _build_sub_agent_response(rel: AgentSubAgent, session: AsyncSession) -> SubAgentResponse:
    sub = await session.get(Agent, rel.sub_agent_id)
    name = sub.name if sub else str(rel.sub_agent_id)
    description = sub.system_prompt[:100] if sub else None
    return SubAgentResponse(
        sub_agent_id=rel.sub_agent_id,
        sub_agent_name=name,
        sub_agent_description=description,
        max_calls=rel.max_calls,
        timeout_seconds=rel.timeout_seconds,
        condition=rel.condition,
        priority=rel.priority,
    )


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    agent = await session.get(Agent, agent_id)
    if not agent or agent.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Agent not found")

    result = await session.execute(
        select(AgentSubAgent)
        .where(
            AgentSubAgent.parent_agent_id == agent_id,
            AgentSubAgent.deleted_at.is_(None),
        )
        .order_by(AgentSubAgent.priority)
    )
    relations = result.scalars().all()
    sub_agents = [await _build_sub_agent_response(rel, session) for rel in relations]

    agent_data = agent.model_dump()
    agent_data["sub_agents"] = [s.model_dump() for s in sub_agents]
    return AgentResponse(**agent_data)


@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: uuid.UUID,
    body: AgentCreate,
    session: AsyncSession = Depends(get_session),
):
    agent = await session.get(Agent, agent_id)
    if not agent or agent.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Agent not found")

    update_data = body.model_dump()
    for key, value in update_data.items():
        setattr(agent, key, value)
    agent.updated_at = datetime.now(timezone.utc)

    session.add(agent)
    await session.commit()
    await session.refresh(agent)
    return AgentResponse(**agent.model_dump())


@router.delete("/{agent_id}", status_code=204)
async def delete_agent(agent_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    agent = await session.get(Agent, agent_id)
    if not agent or agent.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Agent not found")

    now = datetime.now(timezone.utc)
    agent.deleted_at = now
    session.add(agent)

    # Cascade soft-delete to AgentSubAgent relationships (parent or child side)
    relations_result = await session.execute(
        select(AgentSubAgent).where(
            (
                (AgentSubAgent.parent_agent_id == agent_id)
                | (AgentSubAgent.sub_agent_id == agent_id)
            ),
            AgentSubAgent.deleted_at.is_(None),
        )
    )
    for rel in relations_result.scalars().all():
        rel.deleted_at = now
        session.add(rel)

    await session.commit()
