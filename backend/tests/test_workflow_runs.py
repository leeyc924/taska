import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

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
from app.routers.workflow_runs import get_engine, _get_engine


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
def mock_engine():
    eng = MagicMock()
    eng.request_pause = MagicMock()
    eng.request_resume = MagicMock()
    eng.request_stop = MagicMock()
    return eng


@pytest.fixture
async def client(db_session, mock_engine):
    async def override_session():
        yield db_session

    def override_engine():
        return mock_engine

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_engine] = override_engine
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


async def _seed(session: AsyncSession):
    """Seed a full workflow with run and step executions."""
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
        context={"task_input": "desc", "step_results": {}, "shared_data": {}, "injected": [], "messages": []},
    )
    session.add(run)
    await session.flush()

    se = StepExecution(
        workflow_run_id=run.id,
        step_id=step.id,
        status=ExecutionStatus.pending,
    )
    session.add(se)
    await session.commit()

    return {"run": run, "step_execution": se, "step": step}


class TestListWorkflowRuns:
    @pytest.mark.asyncio
    async def test_empty_list(self, client):
        resp = await client.get("/api/workflow-runs")
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_returns_seeded_run(self, client, db_session):
        seed = await _seed(db_session)
        resp = await client.get("/api/workflow-runs")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["id"] == str(seed["run"].id)

    @pytest.mark.asyncio
    async def test_pagination(self, client, db_session):
        seed = await _seed(db_session)
        resp = await client.get("/api/workflow-runs?page=1&limit=1")
        assert resp.status_code == 200
        data = resp.json()
        assert data["limit"] == 1


class TestGetWorkflowRun:
    @pytest.mark.asyncio
    async def test_returns_run_with_executions(self, client, db_session):
        seed = await _seed(db_session)
        resp = await client.get(f"/api/workflow-runs/{seed['run'].id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == str(seed["run"].id)
        assert len(data["step_executions"]) == 1

    @pytest.mark.asyncio
    async def test_404_for_missing(self, client):
        resp = await client.get(f"/api/workflow-runs/{uuid.uuid4()}")
        assert resp.status_code == 404


class TestPauseRun:
    @pytest.mark.asyncio
    async def test_pause_running_run(self, client, db_session, mock_engine):
        seed = await _seed(db_session)
        resp = await client.post(f"/api/workflow-runs/{seed['run'].id}/pause")
        assert resp.status_code == 200
        assert resp.json()["status"] == "pause_requested"
        mock_engine.request_pause.assert_called_once_with(str(seed["run"].id))

    @pytest.mark.asyncio
    async def test_pause_non_running_fails(self, client, db_session):
        seed = await _seed(db_session)
        # Change status to pending
        seed["run"].status = RunStatus.pending
        db_session.add(seed["run"])
        await db_session.commit()
        resp = await client.post(f"/api/workflow-runs/{seed['run'].id}/pause")
        assert resp.status_code == 409


class TestResumeRun:
    @pytest.mark.asyncio
    async def test_resume_paused_run(self, client, db_session, mock_engine):
        seed = await _seed(db_session)
        seed["run"].status = RunStatus.paused
        db_session.add(seed["run"])
        await db_session.commit()
        resp = await client.post(f"/api/workflow-runs/{seed['run'].id}/resume")
        assert resp.status_code == 200
        mock_engine.request_resume.assert_called_once()

    @pytest.mark.asyncio
    async def test_resume_non_paused_fails(self, client, db_session):
        seed = await _seed(db_session)
        resp = await client.post(f"/api/workflow-runs/{seed['run'].id}/resume")
        assert resp.status_code == 409


class TestStopRun:
    @pytest.mark.asyncio
    async def test_stop_running_run(self, client, db_session, mock_engine):
        seed = await _seed(db_session)
        resp = await client.post(f"/api/workflow-runs/{seed['run'].id}/stop")
        assert resp.status_code == 200
        mock_engine.request_stop.assert_called_once()

    @pytest.mark.asyncio
    async def test_stop_done_run_fails(self, client, db_session):
        seed = await _seed(db_session)
        seed["run"].status = RunStatus.done
        db_session.add(seed["run"])
        await db_session.commit()
        resp = await client.post(f"/api/workflow-runs/{seed['run'].id}/stop")
        assert resp.status_code == 409


class TestInjectMessage:
    @pytest.mark.asyncio
    async def test_injects_message_into_context(self, client, db_session):
        seed = await _seed(db_session)
        resp = await client.post(
            f"/api/workflow-runs/{seed['run'].id}/inject",
            json={"message": "please focus on X"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "message_injected"

        # Verify context updated
        await db_session.refresh(seed["run"])
        assert len(seed["run"].context["injected"]) == 1
        assert seed["run"].context["injected"][0]["message"] == "please focus on X"

    @pytest.mark.asyncio
    async def test_inject_404(self, client):
        resp = await client.post(
            f"/api/workflow-runs/{uuid.uuid4()}/inject",
            json={"message": "x"},
        )
        assert resp.status_code == 404


class TestRetryStepExecution:
    @pytest.mark.asyncio
    async def test_retry_failed_execution(self, client, db_session):
        seed = await _seed(db_session)
        se = seed["step_execution"]
        se.status = ExecutionStatus.failed
        se.error = "something broke"
        db_session.add(se)
        await db_session.commit()

        resp = await client.post(f"/api/step-executions/{se.id}/retry")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "pending"
        assert data["retry_count"] == 1
        assert data["error"] is None

    @pytest.mark.asyncio
    async def test_retry_non_failed_returns_409(self, client, db_session):
        seed = await _seed(db_session)
        resp = await client.post(
            f"/api/step-executions/{seed['step_execution'].id}/retry"
        )
        assert resp.status_code == 409

    @pytest.mark.asyncio
    async def test_retry_404(self, client):
        resp = await client.post(f"/api/step-executions/{uuid.uuid4()}/retry")
        assert resp.status_code == 404


class TestSkipStepExecution:
    @pytest.mark.asyncio
    async def test_skip_pending_execution(self, client, db_session):
        seed = await _seed(db_session)
        resp = await client.post(
            f"/api/step-executions/{seed['step_execution'].id}/skip"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "skipped"

    @pytest.mark.asyncio
    async def test_skip_running_returns_409(self, client, db_session):
        seed = await _seed(db_session)
        se = seed["step_execution"]
        se.status = ExecutionStatus.running
        db_session.add(se)
        await db_session.commit()
        resp = await client.post(f"/api/step-executions/{se.id}/skip")
        assert resp.status_code == 409

    @pytest.mark.asyncio
    async def test_skip_404(self, client):
        resp = await client.post(f"/api/step-executions/{uuid.uuid4()}/skip")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_skip_failed_execution(self, client, db_session):
        seed = await _seed(db_session)
        se = seed["step_execution"]
        se.status = ExecutionStatus.failed
        se.error = "something broke"
        db_session.add(se)
        await db_session.commit()
        resp = await client.post(f"/api/step-executions/{se.id}/skip")
        assert resp.status_code == 200
        assert resp.json()["status"] == "skipped"


class TestPauseRunNotFound:
    @pytest.mark.asyncio
    async def test_pause_not_found(self, client):
        resp = await client.post(f"/api/workflow-runs/{uuid.uuid4()}/pause")
        assert resp.status_code == 404


class TestResumeRunNotFound:
    @pytest.mark.asyncio
    async def test_resume_not_found(self, client):
        resp = await client.post(f"/api/workflow-runs/{uuid.uuid4()}/resume")
        assert resp.status_code == 404


class TestStopRunNotFound:
    @pytest.mark.asyncio
    async def test_stop_not_found(self, client):
        resp = await client.post(f"/api/workflow-runs/{uuid.uuid4()}/stop")
        assert resp.status_code == 404


class TestStopPausedRun:
    @pytest.mark.asyncio
    async def test_stop_paused_run(self, client, db_session, mock_engine):
        seed = await _seed(db_session)
        seed["run"].status = RunStatus.paused
        db_session.add(seed["run"])
        await db_session.commit()
        resp = await client.post(f"/api/workflow-runs/{seed['run'].id}/stop")
        assert resp.status_code == 200
        mock_engine.request_stop.assert_called_once()


class TestInjectNoCurrentStep:
    @pytest.mark.asyncio
    async def test_inject_no_running_or_pending_step(self, client, db_session):
        """Inject when all step executions are done."""
        seed = await _seed(db_session)
        se = seed["step_execution"]
        se.status = ExecutionStatus.done
        db_session.add(se)
        await db_session.commit()

        resp = await client.post(
            f"/api/workflow-runs/{seed['run'].id}/inject",
            json={"message": "hello"},
        )
        assert resp.status_code == 200
        assert resp.json()["at_step"] == "unknown"


class TestGetEngineInit:
    def test_get_engine_lazy_init(self):
        """Test that _get_engine initializes the engine singleton."""
        import app.routers.workflow_runs as wr_module

        original = wr_module._engine_instance
        wr_module._engine_instance = None
        try:
            engine = _get_engine()
            assert engine is not None
            assert wr_module._engine_instance is engine
        finally:
            wr_module._engine_instance = original

    def test_get_engine_wrapper(self):
        """Test that get_engine() calls _get_engine()."""
        import app.routers.workflow_runs as wr_module

        original = wr_module._engine_instance
        wr_module._engine_instance = None
        try:
            engine = get_engine()
            assert engine is not None
        finally:
            wr_module._engine_instance = original


class TestListWorkflowRunsWithData:
    @pytest.mark.asyncio
    async def test_list_returns_step_executions(self, client, db_session):
        seed = await _seed(db_session)
        resp = await client.get("/api/workflow-runs")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        run = data["items"][0]
        assert len(run["step_executions"]) == 1

    @pytest.mark.asyncio
    async def test_get_returns_step_executions(self, client, db_session):
        seed = await _seed(db_session)
        resp = await client.get(f"/api/workflow-runs/{seed['run'].id}")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["step_executions"]) == 1
