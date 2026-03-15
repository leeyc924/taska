# backend/tests/test_models.py
import pytest
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.models import Project, Task, Agent, Workflow, Step, WorkflowRun, StepExecution


@pytest.fixture
async def session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as s:
        yield s


@pytest.mark.asyncio
async def test_create_project(session: AsyncSession):
    project = Project(name="Test Project", description="desc")
    session.add(project)
    await session.commit()
    await session.refresh(project)
    assert project.id is not None
    assert project.name == "Test Project"


@pytest.mark.asyncio
async def test_create_agent(session: AsyncSession):
    agent = Agent(
        name="Spec Writer",
        system_prompt="You are a spec writer.",
        model="claude-sonnet-4-6",
        max_tokens=4096,
        temperature=0.7,
        can_spawn_sub=False,
        max_sub_agents=0,
        default_timeout_ms=300000,
    )
    session.add(agent)
    await session.commit()
    await session.refresh(agent)
    assert agent.id is not None
    assert agent.model == "claude-sonnet-4-6"
