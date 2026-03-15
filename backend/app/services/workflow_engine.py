import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models import (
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
from app.services.agent_runner import AgentRunner
from app.services.context_manager import ContextManager
from app.services.connection_manager import manager as ws_manager
from app.services.langfuse_client import LangfuseClient
from app.utils.file_store import FileStore


class WorkflowEngine:
    """Orchestrates sequential pipeline execution."""

    def __init__(
        self,
        session_factory,
        agent_runner: AgentRunner | None = None,
        langfuse_client: LangfuseClient | None = None,
    ) -> None:
        self.session_factory = session_factory
        self.agent_runner = agent_runner or AgentRunner()
        self.langfuse = langfuse_client or LangfuseClient()
        self.file_store = FileStore()
        self._pause_flags: dict[str, bool] = {}
        self._stop_flags: dict[str, bool] = {}

    async def execute(self, workflow_run_id: uuid.UUID) -> None:
        """Execute a workflow run from start to finish."""
        run_id_str = str(workflow_run_id)

        async with self.session_factory() as session:
            run = await session.get(WorkflowRun, workflow_run_id)
            if not run:
                return

            workflow = await session.get(Workflow, run.workflow_id)
            task = await session.get(Task, workflow.task_id)

            result = await session.execute(
                select(Step)
                .where(Step.workflow_id == workflow.id)
                .order_by(Step.order)
            )
            steps = result.scalars().all()

            exec_result = await session.execute(
                select(StepExecution).where(
                    StepExecution.workflow_run_id == run.id
                )
            )
            step_executions = {
                str(se.step_id): se for se in exec_result.scalars().all()
            }

            run.status = RunStatus.running
            run.started_at = datetime.now(timezone.utc)
            task.status = TaskStatus.running
            session.add_all([run, task])
            await session.commit()

        trace_id = self.langfuse.create_trace(run_id_str, task.title)
        context = run.context or ContextManager.initialize(task.description or "")

        for step in steps:
            step_id_str = str(step.id)

            if self._stop_flags.get(run_id_str):
                await self._handle_stop(
                    workflow_run_id, step, context,
                    project_id=str(workflow.task_id),
                    task_id=str(task.id),
                )
                return

            if self._pause_flags.get(run_id_str):
                await self._handle_pause(workflow_run_id, context)
                return

            async with self.session_factory() as session:
                agent = await session.get(Agent, step.agent_id)
                se = step_executions.get(step_id_str)
                if not se or se.status in (
                    ExecutionStatus.done,
                    ExecutionStatus.skipped,
                ):
                    continue

                se.status = ExecutionStatus.running
                se.started_at = datetime.now(timezone.utc)
                se.input_context = context
                session.add(se)
                await session.commit()

            await ws_manager.broadcast(
                run_id_str,
                {
                    "event": "step_started",
                    "data": {"step_id": step_id_str, "agent": agent.name},
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
            )

            span = self.langfuse.create_span(
                trace_id or "", f"step-{step.order}", agent.name
            )
            span_id = getattr(span, "id", None) if span else None

            try:
                timeout = step.timeout_ms or agent.default_timeout_ms
                agent_result = await self.agent_runner.run(
                    system_prompt=agent.system_prompt,
                    user_message=str(context),
                    model=agent.model,
                    max_tokens=agent.max_tokens,
                    temperature=agent.temperature,
                    timeout_ms=timeout,
                    project_id=str(workflow.task_id),
                    task_id=str(task.id),
                    run_id=str(workflow_run_id),
                    step_id=step_id_str,
                    on_log=lambda msg: ws_manager.broadcast(
                        run_id_str,
                        {
                            "event": "log_line",
                            "data": {"message": msg, "step_id": step_id_str},
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                        },
                    ),
                    can_spawn_sub=agent.can_spawn_sub,
                    max_sub_agents=agent.max_sub_agents,
                    prompt_name=agent.prompt_name,
                    prompt_label=agent.prompt_label,
                )

                if trace_id:
                    self.langfuse.log_generation(
                        trace_id=trace_id,
                        span_id=span_id,
                        model=agent_result.model,
                        input_text=str(context),
                        output_text=agent_result.output_text,
                        usage={
                            "input_tokens": agent_result.input_tokens,
                            "output_tokens": agent_result.output_tokens,
                        },
                    )

                context = ContextManager.append_step_result(
                    context,
                    step_id_str,
                    agent_result.summary,
                    agent_result.artifacts,
                )

                async with self.session_factory() as session:
                    se = await session.get(StepExecution, se.id)
                    se.status = ExecutionStatus.done
                    se.output_context = {"summary": agent_result.summary}
                    se.token_usage = {
                        "input_tokens": agent_result.input_tokens,
                        "output_tokens": agent_result.output_tokens,
                    }
                    if agent_result.routing_decision:
                        se.routing_decision = {
                            "model": agent_result.routing_decision.model,
                            "reason": agent_result.routing_decision.reason,
                        }
                    se.duration_ms = agent_result.duration_ms
                    se.finished_at = datetime.now(timezone.utc)

                    run = await session.get(WorkflowRun, workflow_run_id)
                    run.context = context
                    session.add_all([se, run])
                    await session.commit()

                await ws_manager.broadcast(
                    run_id_str,
                    {
                        "event": "step_completed",
                        "data": {
                            "step_id": step_id_str,
                            "summary": agent_result.summary,
                        },
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    },
                )

                # Check pause/stop flags after each Claude API response
                if self._stop_flags.get(run_id_str):
                    await self._handle_stop(
                        workflow_run_id, step, context,
                        project_id=str(workflow.task_id),
                        task_id=str(task.id),
                    )
                    return

                if self._pause_flags.get(run_id_str):
                    await self._handle_pause(workflow_run_id, context)
                    return

            except Exception as e:
                async with self.session_factory() as session:
                    se = await session.get(StepExecution, se.id)
                    se.status = ExecutionStatus.failed
                    se.error = str(e)
                    se.finished_at = datetime.now(timezone.utc)

                    run = await session.get(WorkflowRun, workflow_run_id)
                    run.status = RunStatus.failed
                    run.finished_at = datetime.now(timezone.utc)
                    run.context = context

                    task_obj = await session.get(Task, task.id)
                    task_obj.status = TaskStatus.failed

                    session.add_all([se, run, task_obj])
                    await session.commit()

                await ws_manager.broadcast(
                    run_id_str,
                    {
                        "event": "step_failed",
                        "data": {"step_id": step_id_str, "error": str(e)},
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    },
                )
                return

        async with self.session_factory() as session:
            run = await session.get(WorkflowRun, workflow_run_id)
            run.status = RunStatus.done
            run.finished_at = datetime.now(timezone.utc)
            run.context = context

            task_obj = await session.get(Task, task.id)
            task_obj.status = TaskStatus.done

            session.add_all([run, task_obj])
            await session.commit()

        self.langfuse.flush()

    async def _handle_stop(
        self,
        run_id: uuid.UUID,
        current_step: Step,
        context: dict[str, Any],
        project_id: str = "",
        task_id: str = "",
    ) -> None:
        run_id_str = str(run_id)

        # Mark any in-progress artifacts as partial
        await self.file_store.mark_partial_artifacts(
            project_id=project_id,
            task_id=task_id,
            run_id=run_id_str,
            step_id=str(current_step.id),
            started_at_timestamp=datetime.now(timezone.utc).timestamp() - 3600,
        )

        async with self.session_factory() as session:
            run = await session.get(WorkflowRun, run_id)
            run.status = RunStatus.failed
            run.finished_at = datetime.now(timezone.utc)
            run.context = context

            result = await session.execute(
                select(StepExecution).where(
                    StepExecution.workflow_run_id == run_id,
                    StepExecution.status == ExecutionStatus.pending,
                )
            )
            for se in result.scalars().all():
                se.status = ExecutionStatus.cancelled
            session.add(run)
            await session.commit()

        self._stop_flags.pop(run_id_str, None)
        self.langfuse.flush()

    async def _handle_pause(
        self, run_id: uuid.UUID, context: dict[str, Any]
    ) -> None:
        run_id_str = str(run_id)
        async with self.session_factory() as session:
            run = await session.get(WorkflowRun, run_id)
            run.status = RunStatus.paused
            run.context = context
            session.add(run)
            await session.commit()
        self._pause_flags.pop(run_id_str, None)

    def request_pause(self, run_id: str) -> None:
        self._pause_flags[run_id] = True

    def request_stop(self, run_id: str) -> None:
        self._stop_flags[run_id] = True

    def request_resume(self, run_id: str) -> None:
        self._pause_flags.pop(run_id, None)
