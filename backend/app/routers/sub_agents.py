# backend/app/routers/sub_agents.py
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.database import get_session
from app.models.agent import Agent
from app.models.agent_sub_agent import AgentSubAgent
from app.schemas.sub_agent import (
    SubAgentCreate,
    SubAgentUpdate,
    SubAgentResponse,
    SubAgentReorder,
)

router = APIRouter(prefix="/api/agents", tags=["sub-agents"])


async def _get_active_agent(agent_id: uuid.UUID, session: AsyncSession) -> Agent:
    agent = await session.get(Agent, agent_id)
    if not agent or agent.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


async def _build_response(rel: AgentSubAgent, session: AsyncSession) -> SubAgentResponse:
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


@router.get("/{agent_id}/sub-agents", response_model=list[SubAgentResponse])
async def list_sub_agents(
    agent_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
):
    await _get_active_agent(agent_id, session)
    result = await session.execute(
        select(AgentSubAgent)
        .where(
            AgentSubAgent.parent_agent_id == agent_id,
            AgentSubAgent.deleted_at.is_(None),
        )
        .order_by(AgentSubAgent.priority)
    )
    relations = result.scalars().all()
    return [await _build_response(rel, session) for rel in relations]


@router.post("/{agent_id}/sub-agents", status_code=201, response_model=SubAgentResponse)
async def add_sub_agent(
    agent_id: uuid.UUID,
    body: SubAgentCreate,
    session: AsyncSession = Depends(get_session),
):
    await _get_active_agent(agent_id, session)

    # Cannot add self as sub-agent
    if body.sub_agent_id == agent_id:
        raise HTTPException(status_code=400, detail="Cannot add self as sub-agent")

    # Sub agent must exist and not be deleted
    sub = await session.get(Agent, body.sub_agent_id)
    if not sub or sub.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Sub-agent not found")

    # No duplicate registration (check active relations)
    existing = await session.execute(
        select(AgentSubAgent).where(
            AgentSubAgent.parent_agent_id == agent_id,
            AgentSubAgent.sub_agent_id == body.sub_agent_id,
            AgentSubAgent.deleted_at.is_(None),
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Sub-agent already registered")

    # 1-level limit: target agent cannot already be a parent (has sub-agents)
    target_as_parent = await session.execute(
        select(AgentSubAgent).where(
            AgentSubAgent.parent_agent_id == body.sub_agent_id,
            AgentSubAgent.deleted_at.is_(None),
        )
    )
    if target_as_parent.scalar_one_or_none():
        raise HTTPException(
            status_code=400,
            detail="Target agent already has sub-agents (max 1 level of nesting)",
        )

    # 1-level limit: current agent cannot already be someone's sub-agent
    parent_as_sub = await session.execute(
        select(AgentSubAgent).where(
            AgentSubAgent.sub_agent_id == agent_id,
            AgentSubAgent.deleted_at.is_(None),
        )
    )
    if parent_as_sub.scalar_one_or_none():
        raise HTTPException(
            status_code=400,
            detail="This agent is already a sub-agent of another agent (max 1 level of nesting)",
        )

    # Priority auto-increment
    max_priority_result = await session.execute(
        select(AgentSubAgent.priority)
        .where(
            AgentSubAgent.parent_agent_id == agent_id,
            AgentSubAgent.deleted_at.is_(None),
        )
        .order_by(AgentSubAgent.priority.desc())
        .limit(1)
    )
    max_priority = max_priority_result.scalar_one_or_none()
    next_priority = (max_priority + 1) if max_priority is not None else 0

    rel = AgentSubAgent(
        parent_agent_id=agent_id,
        sub_agent_id=body.sub_agent_id,
        max_calls=body.max_calls,
        timeout_seconds=body.timeout_seconds,
        condition=body.condition,
        priority=next_priority,
    )
    session.add(rel)
    await session.commit()
    await session.refresh(rel)
    return await _build_response(rel, session)


@router.patch(
    "/{agent_id}/sub-agents/{sub_agent_id}",
    response_model=SubAgentResponse,
)
async def update_sub_agent(
    agent_id: uuid.UUID,
    sub_agent_id: uuid.UUID,
    body: SubAgentUpdate,
    session: AsyncSession = Depends(get_session),
):
    await _get_active_agent(agent_id, session)

    result = await session.execute(
        select(AgentSubAgent).where(
            AgentSubAgent.parent_agent_id == agent_id,
            AgentSubAgent.sub_agent_id == sub_agent_id,
            AgentSubAgent.deleted_at.is_(None),
        )
    )
    rel = result.scalar_one_or_none()
    if not rel:
        raise HTTPException(status_code=404, detail="Sub-agent relationship not found")

    update_data = body.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(rel, key, value)
    rel.updated_at = datetime.now(timezone.utc)

    session.add(rel)
    await session.commit()
    await session.refresh(rel)
    return await _build_response(rel, session)


@router.delete("/{agent_id}/sub-agents/{sub_agent_id}", status_code=204)
async def remove_sub_agent(
    agent_id: uuid.UUID,
    sub_agent_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
):
    await _get_active_agent(agent_id, session)

    result = await session.execute(
        select(AgentSubAgent).where(
            AgentSubAgent.parent_agent_id == agent_id,
            AgentSubAgent.sub_agent_id == sub_agent_id,
            AgentSubAgent.deleted_at.is_(None),
        )
    )
    rel = result.scalar_one_or_none()
    if not rel:
        raise HTTPException(status_code=404, detail="Sub-agent relationship not found")

    rel.deleted_at = datetime.now(timezone.utc)
    session.add(rel)
    await session.commit()


@router.post("/{agent_id}/sub-agents/reorder", response_model=list[SubAgentResponse])
async def reorder_sub_agents(
    agent_id: uuid.UUID,
    body: SubAgentReorder,
    session: AsyncSession = Depends(get_session),
):
    await _get_active_agent(agent_id, session)

    result = await session.execute(
        select(AgentSubAgent).where(
            AgentSubAgent.parent_agent_id == agent_id,
            AgentSubAgent.deleted_at.is_(None),
        )
    )
    relations = {rel.sub_agent_id: rel for rel in result.scalars().all()}

    for new_priority, sub_id in enumerate(body.ordered_sub_agent_ids):
        rel = relations.get(sub_id)
        if not rel:
            raise HTTPException(
                status_code=404,
                detail=f"Sub-agent {sub_id} not found in this agent's sub-agents",
            )
        rel.priority = new_priority
        rel.updated_at = datetime.now(timezone.utc)
        session.add(rel)

    await session.commit()

    updated_result = await session.execute(
        select(AgentSubAgent)
        .where(
            AgentSubAgent.parent_agent_id == agent_id,
            AgentSubAgent.deleted_at.is_(None),
        )
        .order_by(AgentSubAgent.priority)
    )
    updated_relations = updated_result.scalars().all()
    return [await _build_response(rel, session) for rel in updated_relations]
