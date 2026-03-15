import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

import app.models  # noqa: F401
from app.models import (
    Project,
    Task,
    TaskStatus,
    Workflow,
    Step,
    Agent,
    WorkflowRun,
    StepExecution,
    RunStatus,
    ExecutionStatus,
)
from app.services.agent_runner import AgentResult
from app.services.model_router import RoutingDecision
from app.services.workflow_engine import WorkflowEngine
from app.services.context_manager import ContextManager


@pytest.fixture
async def engine_db():
    """Create an in-memory DB and return a session factory."""
    db_engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with db_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    factory = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)
    yield factory
    await db_engine.dispose()


async def _seed_workflow(factory, num_steps: int = 2):
    """Create project -> task -> workflow -> steps -> agents -> run -> step_executions."""
    async with factory() as session:
        project = Project(name="Test Project")
        session.add(project)
        await session.flush()

        task = Task(project_id=project.id, title="Test Task", description="Do things")
        session.add(task)
        await session.flush()

        workflow = Workflow(task_id=task.id)
        session.add(workflow)
        await session.flush()

        agents = []
        steps = []
        for i in range(num_steps):
            agent = Agent(
                name=f"Agent-{i}",
                system_prompt=f"You are agent {i}",
                model="test-model",
                max_tokens=100,
                temperature=0.5,
                default_timeout_ms=5000,
            )
            session.add(agent)
            await session.flush()
            agents.append(agent)

            step = Step(workflow_id=workflow.id, agent_id=agent.id, order=i)
            session.add(step)
            await session.flush()
            steps.append(step)

        context = ContextManager.initialize("Do things")
        run = WorkflowRun(
            workflow_id=workflow.id,
            run_number=1,
            status=RunStatus.pending,
            context=context,
        )
        session.add(run)
        await session.flush()

        step_executions = []
        for step in steps:
            se = StepExecution(
                workflow_run_id=run.id,
                step_id=step.id,
                status=ExecutionStatus.pending,
            )
            session.add(se)
            await session.flush()
            step_executions.append(se)

        await session.commit()

    return {
        "project": project,
        "task": task,
        "workflow": workflow,
        "agents": agents,
        "steps": steps,
        "run": run,
        "step_executions": step_executions,
    }


def _make_mock_runner(results: list[AgentResult] | None = None):
    """Create a mock AgentRunner that returns sequential results."""
    mock = AsyncMock(spec=["run"])
    if results is None:
        results = [
            AgentResult(
                output_text=f"output-{i}",
                summary=f"summary-{i}",
                artifacts=[],
                input_tokens=10,
                output_tokens=20,
                duration_ms=100,
                model="test-model",
            )
            for i in range(10)
        ]
    mock.run = AsyncMock(side_effect=results)
    return mock


class TestWorkflowEngineExecute:
    @pytest.mark.asyncio
    async def test_two_steps_execute_sequentially(self, engine_db):
        seed = await _seed_workflow(engine_db, num_steps=2)
        mock_runner = _make_mock_runner()
        engine = WorkflowEngine(session_factory=engine_db, agent_runner=mock_runner)

        await engine.execute(seed["run"].id)

        assert mock_runner.run.call_count == 2

        # Verify first call used first agent's prompt
        first_call = mock_runner.run.call_args_list[0]
        assert first_call.kwargs["system_prompt"] == "You are agent 0"

        second_call = mock_runner.run.call_args_list[1]
        assert second_call.kwargs["system_prompt"] == "You are agent 1"

    @pytest.mark.asyncio
    async def test_context_flows_between_steps(self, engine_db):
        seed = await _seed_workflow(engine_db, num_steps=2)
        mock_runner = _make_mock_runner()
        engine = WorkflowEngine(session_factory=engine_db, agent_runner=mock_runner)

        await engine.execute(seed["run"].id)

        # Second call should include step-0 result in context
        second_call = mock_runner.run.call_args_list[1]
        user_msg = second_call.kwargs["user_message"]
        assert "summary-0" in user_msg

    @pytest.mark.asyncio
    async def test_statuses_update_correctly(self, engine_db):
        seed = await _seed_workflow(engine_db, num_steps=2)
        mock_runner = _make_mock_runner()
        engine = WorkflowEngine(session_factory=engine_db, agent_runner=mock_runner)

        await engine.execute(seed["run"].id)

        async with engine_db() as session:
            run = await session.get(WorkflowRun, seed["run"].id)
            assert run.status == RunStatus.done
            assert run.finished_at is not None

            task = await session.get(Task, seed["task"].id)
            assert task.status == TaskStatus.done

            for se_seed in seed["step_executions"]:
                se = await session.get(StepExecution, se_seed.id)
                assert se.status == ExecutionStatus.done
                assert se.duration_ms is not None

    @pytest.mark.asyncio
    async def test_stop_cancels_remaining_steps(self, engine_db):
        seed = await _seed_workflow(engine_db, num_steps=2)
        mock_runner = _make_mock_runner()
        engine = WorkflowEngine(session_factory=engine_db, agent_runner=mock_runner)

        # Set stop flag before execution
        engine.request_stop(str(seed["run"].id))

        await engine.execute(seed["run"].id)

        # No agent should have run
        assert mock_runner.run.call_count == 0

        async with engine_db() as session:
            run = await session.get(WorkflowRun, seed["run"].id)
            assert run.status == RunStatus.failed

            for se_seed in seed["step_executions"]:
                se = await session.get(StepExecution, se_seed.id)
                assert se.status == ExecutionStatus.cancelled

    @pytest.mark.asyncio
    async def test_pause_stops_execution(self, engine_db):
        seed = await _seed_workflow(engine_db, num_steps=2)
        mock_runner = _make_mock_runner()
        engine = WorkflowEngine(session_factory=engine_db, agent_runner=mock_runner)

        engine.request_pause(str(seed["run"].id))

        await engine.execute(seed["run"].id)

        assert mock_runner.run.call_count == 0

        async with engine_db() as session:
            run = await session.get(WorkflowRun, seed["run"].id)
            assert run.status == RunStatus.paused

    @pytest.mark.asyncio
    async def test_agent_failure_marks_run_failed(self, engine_db):
        seed = await _seed_workflow(engine_db, num_steps=2)
        mock_runner = AsyncMock(spec=["run"])
        mock_runner.run = AsyncMock(side_effect=RuntimeError("agent crashed"))
        engine = WorkflowEngine(session_factory=engine_db, agent_runner=mock_runner)

        await engine.execute(seed["run"].id)

        async with engine_db() as session:
            run = await session.get(WorkflowRun, seed["run"].id)
            assert run.status == RunStatus.failed

            task = await session.get(Task, seed["task"].id)
            assert task.status == TaskStatus.failed

    @pytest.mark.asyncio
    async def test_nonexistent_run_returns_early(self, engine_db):
        mock_runner = _make_mock_runner()
        engine = WorkflowEngine(session_factory=engine_db, agent_runner=mock_runner)
        # Should not raise
        await engine.execute(uuid.uuid4())
        assert mock_runner.run.call_count == 0


class TestWorkflowEngineFlags:
    def test_request_pause_sets_flag(self):
        engine = WorkflowEngine(session_factory=None)
        engine.request_pause("run-1")
        assert engine._pause_flags["run-1"] is True

    def test_request_stop_sets_flag(self):
        engine = WorkflowEngine(session_factory=None)
        engine.request_stop("run-1")
        assert engine._stop_flags["run-1"] is True

    def test_request_resume_clears_pause(self):
        engine = WorkflowEngine(session_factory=None)
        engine.request_pause("run-1")
        engine.request_resume("run-1")
        assert "run-1" not in engine._pause_flags


class TestWorkflowEngineSkippedStep:
    @pytest.mark.asyncio
    async def test_skipped_step_is_not_run(self, engine_db):
        """If a step execution is already done/skipped, the agent is not called."""
        seed = await _seed_workflow(engine_db, num_steps=2)
        # Mark the first step execution as done
        async with engine_db() as session:
            se = await session.get(StepExecution, seed["step_executions"][0].id)
            se.status = ExecutionStatus.done
            session.add(se)
            await session.commit()

        mock_runner = _make_mock_runner()
        engine = WorkflowEngine(session_factory=engine_db, agent_runner=mock_runner)
        await engine.execute(seed["run"].id)

        # Only the second step should be run
        assert mock_runner.run.call_count == 1

    @pytest.mark.asyncio
    async def test_skipped_execution_status_is_preserved(self, engine_db):
        """If a step execution is skipped, it stays skipped after run."""
        seed = await _seed_workflow(engine_db, num_steps=2)
        async with engine_db() as session:
            se = await session.get(StepExecution, seed["step_executions"][0].id)
            se.status = ExecutionStatus.skipped
            session.add(se)
            await session.commit()

        mock_runner = _make_mock_runner()
        engine = WorkflowEngine(session_factory=engine_db, agent_runner=mock_runner)
        await engine.execute(seed["run"].id)

        async with engine_db() as session:
            se = await session.get(StepExecution, seed["step_executions"][0].id)
            assert se.status == ExecutionStatus.skipped

        assert mock_runner.run.call_count == 1


class TestWorkflowEngineLangfuse:
    @pytest.mark.asyncio
    async def test_langfuse_log_generation_called(self, engine_db):
        """When langfuse creates a trace, log_generation is called for each step."""
        seed = await _seed_workflow(engine_db, num_steps=1)
        mock_runner = _make_mock_runner()

        mock_langfuse = MagicMock()
        mock_langfuse.create_trace.return_value = "trace-123"
        mock_span = MagicMock()
        mock_span.id = "span-123"
        mock_langfuse.create_span.return_value = mock_span
        mock_langfuse.log_generation = MagicMock()
        mock_langfuse.flush = MagicMock()

        engine = WorkflowEngine(
            session_factory=engine_db,
            agent_runner=mock_runner,
            langfuse_client=mock_langfuse,
        )
        await engine.execute(seed["run"].id)

        mock_langfuse.log_generation.assert_called_once()
        mock_langfuse.flush.assert_called_once()


class TestWorkflowEngineStopAfterStep:
    @pytest.mark.asyncio
    async def test_stop_after_completing_step(self, engine_db):
        """Stop flag checked after step completes stops further execution."""
        seed = await _seed_workflow(engine_db, num_steps=2)

        call_count = 0

        async def run_and_set_stop(**kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # Set stop flag during first step execution
                engine.request_stop(str(seed["run"].id))
            return AgentResult(
                output_text=f"output-{call_count}",
                summary=f"summary-{call_count}",
                artifacts=[],
                input_tokens=10,
                output_tokens=20,
                duration_ms=100,
                model="test-model",
            )

        mock_runner = AsyncMock(spec=["run"])
        mock_runner.run = AsyncMock(side_effect=run_and_set_stop)

        engine = WorkflowEngine(session_factory=engine_db, agent_runner=mock_runner)
        await engine.execute(seed["run"].id)

        # Only the first step should have run
        assert mock_runner.run.call_count == 1

        async with engine_db() as session:
            run = await session.get(WorkflowRun, seed["run"].id)
            assert run.status == RunStatus.failed

    @pytest.mark.asyncio
    async def test_pause_after_completing_step(self, engine_db):
        """Pause flag checked after step completes pauses execution."""
        seed = await _seed_workflow(engine_db, num_steps=2)

        call_count = 0

        async def run_and_set_pause(**kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                engine.request_pause(str(seed["run"].id))
            return AgentResult(
                output_text=f"output-{call_count}",
                summary=f"summary-{call_count}",
                artifacts=[],
                input_tokens=10,
                output_tokens=20,
                duration_ms=100,
                model="test-model",
            )

        mock_runner = AsyncMock(spec=["run"])
        mock_runner.run = AsyncMock(side_effect=run_and_set_pause)

        engine = WorkflowEngine(session_factory=engine_db, agent_runner=mock_runner)
        await engine.execute(seed["run"].id)

        assert mock_runner.run.call_count == 1

        async with engine_db() as session:
            run = await session.get(WorkflowRun, seed["run"].id)
            assert run.status == RunStatus.paused


class TestWorkflowEngineRoutingDecision:
    @pytest.mark.asyncio
    async def test_routing_decision_stored_in_step_execution(self, engine_db):
        """When agent_result includes routing_decision, it is saved to StepExecution."""
        seed = await _seed_workflow(engine_db, num_steps=1)
        results = [
            AgentResult(
                output_text="output",
                summary="summary",
                artifacts=[],
                input_tokens=10,
                output_tokens=20,
                duration_ms=100,
                model="claude-haiku-4-5",
                routing_decision=RoutingDecision(
                    model="claude-haiku-4-5", reason="simple_prompt"
                ),
            ),
        ]
        mock_runner = _make_mock_runner(results)
        engine = WorkflowEngine(session_factory=engine_db, agent_runner=mock_runner)

        await engine.execute(seed["run"].id)

        async with engine_db() as session:
            se = await session.get(StepExecution, seed["step_executions"][0].id)
            assert se.routing_decision is not None
            assert se.routing_decision["model"] == "claude-haiku-4-5"
            assert se.routing_decision["reason"] == "simple_prompt"
