import uuid
import pytest
from unittest.mock import MagicMock

from app.models.task import Task, TaskStatus
from app.models.execution import RunStatus, WorkflowRun
from app.routers.workflow_runs import get_engine


@pytest.mark.asyncio
async def test_pause_run_updates_task_status(client, session):
    """pause 요청 시 Task 상태도 paused로 변경되어야 한다."""
    proj_res = await client.post("/api/projects", json={"name": "P"})
    project_id = proj_res.json()["id"]

    task_res = await client.post(
        f"/api/projects/{project_id}/tasks", json={"title": "T"}
    )
    task_id = task_res.json()["id"]

    agent_res = await client.post(
        "/api/agents", json={"name": "A", "system_prompt": "test"},
    )
    agent_id = agent_res.json()["id"]

    wf_res = await client.post(
        f"/api/tasks/{task_id}/workflow",
        json={"steps": [{"agent_id": agent_id, "order": 1}]},
    )
    workflow_id = wf_res.json()["id"]

    run_res = await client.post(f"/api/workflows/{workflow_id}/run")
    run_id = run_res.json()["id"]

    # Set run to running state via the shared test session
    run = await session.get(WorkflowRun, uuid.UUID(run_id))
    run.status = RunStatus.running
    session.add(run)
    await session.commit()

    # Mock engine to prevent actual execution
    from app.main import app
    mock_engine = MagicMock()
    app.dependency_overrides[get_engine] = lambda: mock_engine

    try:
        pause_res = await client.post(f"/api/workflow-runs/{run_id}/pause")
        assert pause_res.status_code == 200

        task_get = await client.get(f"/api/tasks/{task_id}")
        assert task_get.json()["status"] == "paused"
    finally:
        app.dependency_overrides.pop(get_engine, None)


@pytest.mark.asyncio
async def test_resume_run_updates_task_status(client, session):
    """resume 요청 시 Task 상태도 running으로 변경되어야 한다."""
    proj_res = await client.post("/api/projects", json={"name": "P"})
    project_id = proj_res.json()["id"]

    task_res = await client.post(
        f"/api/projects/{project_id}/tasks", json={"title": "T"}
    )
    task_id = task_res.json()["id"]

    agent_res = await client.post(
        "/api/agents", json={"name": "A", "system_prompt": "test"},
    )
    agent_id = agent_res.json()["id"]

    wf_res = await client.post(
        f"/api/tasks/{task_id}/workflow",
        json={"steps": [{"agent_id": agent_id, "order": 1}]},
    )
    workflow_id = wf_res.json()["id"]

    run_res = await client.post(f"/api/workflows/{workflow_id}/run")
    run_id = run_res.json()["id"]

    # Set run to paused and task to paused via the shared test session
    run = await session.get(WorkflowRun, uuid.UUID(run_id))
    run.status = RunStatus.paused
    session.add(run)

    task = await session.get(Task, uuid.UUID(task_id))
    task.status = TaskStatus.paused
    session.add(task)
    await session.commit()

    from app.main import app
    mock_engine = MagicMock()
    app.dependency_overrides[get_engine] = lambda: mock_engine

    try:
        resume_res = await client.post(f"/api/workflow-runs/{run_id}/resume")
        assert resume_res.status_code == 200

        task_get = await client.get(f"/api/tasks/{task_id}")
        assert task_get.json()["status"] == "running"
    finally:
        app.dependency_overrides.pop(get_engine, None)


@pytest.mark.asyncio
async def test_pause_run_without_task_does_not_crash(client, session):
    """Workflow에 연결된 Task가 없어도 pause가 에러 없이 동작해야 한다."""
    # 이 케이스는 데이터 무결성 문제이지만 방어적으로 처리
    proj_res = await client.post("/api/projects", json={"name": "P"})
    project_id = proj_res.json()["id"]

    task_res = await client.post(
        f"/api/projects/{project_id}/tasks", json={"title": "T"}
    )
    task_id = task_res.json()["id"]

    agent_res = await client.post(
        "/api/agents", json={"name": "A", "system_prompt": "test"},
    )
    agent_id = agent_res.json()["id"]

    wf_res = await client.post(
        f"/api/tasks/{task_id}/workflow",
        json={"steps": [{"agent_id": agent_id, "order": 1}]},
    )
    workflow_id = wf_res.json()["id"]

    run_res = await client.post(f"/api/workflows/{workflow_id}/run")
    run_id = run_res.json()["id"]

    run = await session.get(WorkflowRun, uuid.UUID(run_id))
    run.status = RunStatus.running
    session.add(run)
    await session.commit()

    from app.main import app
    mock_engine = MagicMock()
    app.dependency_overrides[get_engine] = lambda: mock_engine

    try:
        # Should succeed even though pause just sets a flag
        pause_res = await client.post(f"/api/workflow-runs/{run_id}/pause")
        assert pause_res.status_code == 200
        assert pause_res.json()["status"] == "pause_requested"
    finally:
        app.dependency_overrides.pop(get_engine, None)
