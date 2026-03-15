import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

import app.models  # noqa: F401
from app.main import app
from app.database import get_session
from app.models.agent import Agent


@pytest.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as s:
        yield s
    await engine.dispose()


@pytest.fixture
async def client(db_session):
    async def override_session():
        yield db_session

    app.dependency_overrides[get_session] = override_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_generate_with_no_agents(client):
    """When there are no agents, the response should have empty steps."""
    resp = await client.post(
        "/api/workflows/generate",
        json={"task_description": "analyze customer data"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["steps"] == []


@pytest.mark.anyio
async def test_generate_with_matching_agents(client, db_session):
    """Agents whose system_prompt keywords match the task description should be suggested."""
    agent1 = Agent(
        id=uuid.uuid4(),
        name="Data Analyzer",
        system_prompt="You analyze data and produce reports",
        model="claude-sonnet-4-20250514",
    )
    agent2 = Agent(
        id=uuid.uuid4(),
        name="Code Reviewer",
        system_prompt="You review code for quality",
        model="claude-sonnet-4-20250514",
    )
    db_session.add(agent1)
    db_session.add(agent2)
    await db_session.commit()

    resp = await client.post(
        "/api/workflows/generate",
        json={"task_description": "analyze the data in this file"},
    )
    assert resp.status_code == 200
    body = resp.json()
    steps = body["steps"]
    assert len(steps) >= 1
    agent_ids = [s["agent_id"] for s in steps]
    assert str(agent1.id) in agent_ids
    # Code Reviewer should not match "analyze the data"
    assert str(agent2.id) not in agent_ids


@pytest.mark.anyio
async def test_generate_with_specific_keyword_matching(client, db_session):
    """Test that keyword matching works across multiple agents with different keywords."""
    agent_code = Agent(
        id=uuid.uuid4(),
        name="Code Writer",
        system_prompt="You write python code and implement features",
        model="claude-sonnet-4-20250514",
    )
    agent_test = Agent(
        id=uuid.uuid4(),
        name="Test Writer",
        system_prompt="You write tests and verify code coverage",
        model="claude-sonnet-4-20250514",
    )
    agent_deploy = Agent(
        id=uuid.uuid4(),
        name="Deployer",
        system_prompt="You deploy applications to production servers",
        model="claude-sonnet-4-20250514",
    )
    db_session.add_all([agent_code, agent_test, agent_deploy])
    await db_session.commit()

    resp = await client.post(
        "/api/workflows/generate",
        json={"task_description": "write python code and write tests for it"},
    )
    assert resp.status_code == 200
    body = resp.json()
    steps = body["steps"]
    agent_ids = [s["agent_id"] for s in steps]
    # Both code writer and test writer should match
    assert str(agent_code.id) in agent_ids
    assert str(agent_test.id) in agent_ids
    # Deployer should not match
    assert str(agent_deploy.id) not in agent_ids
    # Steps should have sequential order
    orders = [s["order"] for s in steps]
    assert orders == sorted(orders)
    assert orders[0] == 1
    # Each step should have a non-empty rationale
    for step in steps:
        assert len(step["rationale"]) > 0


@pytest.mark.anyio
async def test_generate_excludes_deleted_agents(client, db_session):
    """Soft-deleted agents should not appear in suggestions."""
    from datetime import datetime, timezone

    active_agent = Agent(
        id=uuid.uuid4(),
        name="Active Agent",
        system_prompt="You analyze data and create reports",
        model="claude-sonnet-4-20250514",
    )
    deleted_agent = Agent(
        id=uuid.uuid4(),
        name="Deleted Agent",
        system_prompt="You analyze data and create reports",
        model="claude-sonnet-4-20250514",
        deleted_at=datetime.now(timezone.utc),
    )
    db_session.add_all([active_agent, deleted_agent])
    await db_session.commit()

    resp = await client.post(
        "/api/workflows/generate",
        json={"task_description": "analyze data"},
    )
    assert resp.status_code == 200
    body = resp.json()
    agent_ids = [s["agent_id"] for s in body["steps"]]
    assert str(active_agent.id) in agent_ids
    assert str(deleted_agent.id) not in agent_ids


@pytest.mark.anyio
async def test_generate_empty_task_description(client):
    """Empty task description should return empty steps."""
    resp = await client.post(
        "/api/workflows/generate",
        json={"task_description": ""},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["steps"] == []


@pytest.mark.anyio
async def test_generate_missing_task_description(client):
    """Missing task_description field should return 422."""
    resp = await client.post(
        "/api/workflows/generate",
        json={},
    )
    assert resp.status_code == 422
