import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

import app.models  # noqa: F401
from app.main import app
from app.database import get_session
from app.models import (
    Project,
    Task,
    Workflow,
    Step,
    Agent,
    WorkflowRun,
    StepExecution,
    RunStatus,
    ExecutionStatus,
)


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


async def _seed(session: AsyncSession, *, output_text: str | None = None):
    """Seed a full workflow with run and step execution."""
    project = Project(name="P")
    session.add(project)
    await session.flush()

    task = Task(project_id=project.id, title="T", description="desc")
    session.add(task)
    await session.flush()

    workflow = Workflow(task_id=task.id)
    session.add(workflow)
    await session.flush()

    agent = Agent(
        name="A",
        system_prompt="sys",
        model="m",
        default_timeout_ms=5000,
    )
    session.add(agent)
    await session.flush()

    step = Step(workflow_id=workflow.id, agent_id=agent.id, order=0)
    session.add(step)
    await session.flush()

    run = WorkflowRun(
        workflow_id=workflow.id,
        run_number=1,
        status=RunStatus.running,
        context={},
    )
    session.add(run)
    await session.flush()

    output_context = {"text": output_text} if output_text else None
    se = StepExecution(
        workflow_run_id=run.id,
        step_id=step.id,
        status=ExecutionStatus.done,
        output_context=output_context,
    )
    session.add(se)
    await session.commit()

    return {"run": run, "step_execution": se}


class TestManualScore:
    @pytest.mark.asyncio
    async def test_manual_score_sets_score(self, client, db_session):
        seed = await _seed(db_session)
        se = seed["step_execution"]
        resp = await client.post(
            f"/api/step-executions/{se.id}/score",
            json={"score": 0.85, "source": "manual"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["quality_score"] == 0.85
        assert data["score_source"] == "manual"

    @pytest.mark.asyncio
    async def test_manual_score_not_found(self, client):
        resp = await client.post(
            f"/api/step-executions/{uuid.uuid4()}/score",
            json={"score": 0.5},
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_manual_score_invalid_range(self, client, db_session):
        seed = await _seed(db_session)
        se = seed["step_execution"]
        resp = await client.post(
            f"/api/step-executions/{se.id}/score",
            json={"score": 1.5},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_manual_score_negative_invalid(self, client, db_session):
        seed = await _seed(db_session)
        se = seed["step_execution"]
        resp = await client.post(
            f"/api/step-executions/{se.id}/score",
            json={"score": -0.1},
        )
        assert resp.status_code == 422


class TestAutoScore:
    @pytest.mark.asyncio
    async def test_auto_score_calculates_score(self, client, db_session):
        output_text = "a" * 250  # 250 chars → score = 250/500 = 0.5
        seed = await _seed(db_session, output_text=output_text)
        se = seed["step_execution"]
        resp = await client.post(f"/api/step-executions/{se.id}/auto-score")
        assert resp.status_code == 200
        data = resp.json()
        assert data["score"] == pytest.approx(0.5)
        assert data["source"] == "llm_judge"
        assert "output_length" in data["details"]

    @pytest.mark.asyncio
    async def test_auto_score_caps_at_one(self, client, db_session):
        output_text = "a" * 1000  # 1000 chars → min(1.0, 2.0) = 1.0
        seed = await _seed(db_session, output_text=output_text)
        se = seed["step_execution"]
        resp = await client.post(f"/api/step-executions/{se.id}/auto-score")
        assert resp.status_code == 200
        assert resp.json()["score"] == 1.0

    @pytest.mark.asyncio
    async def test_auto_score_no_output(self, client, db_session):
        seed = await _seed(db_session)  # no output_text → output_context is None
        se = seed["step_execution"]
        resp = await client.post(f"/api/step-executions/{se.id}/auto-score")
        assert resp.status_code == 200
        assert resp.json()["score"] == 0.0

    @pytest.mark.asyncio
    async def test_auto_score_not_found(self, client):
        resp = await client.post(
            f"/api/step-executions/{uuid.uuid4()}/auto-score"
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_auto_score_persists_to_execution(self, client, db_session):
        output_text = "a" * 250
        seed = await _seed(db_session, output_text=output_text)
        se = seed["step_execution"]
        await client.post(f"/api/step-executions/{se.id}/auto-score")

        # Verify it's persisted by fetching via score endpoint
        await db_session.refresh(se)
        assert se.quality_score == pytest.approx(0.5)
        assert se.score_source == "llm_judge"
