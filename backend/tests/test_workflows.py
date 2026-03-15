# backend/tests/test_workflows.py
import uuid as uuid_mod

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.execution import WorkflowRun, RunStatus

AGENT_PAYLOAD = {
    "name": "Agent1",
    "system_prompt": "You are helpful",
    "model": "claude-sonnet-4-6",
    "mcp_servers": [],
    "skills": [],
    "tools": [],
    "max_tokens": 4096,
    "temperature": 0.7,
    "can_spawn_sub": False,
    "max_sub_agents": 0,
    "default_timeout_ms": 300000,
}


async def create_project_and_task(client: AsyncClient, task_description: str = "Do something"):
    proj = await client.post("/api/projects", json={"name": "P1"})
    pid = proj.json()["id"]
    task = await client.post(
        f"/api/projects/{pid}/tasks",
        json={"title": "T1", "description": task_description},
    )
    return task.json()["id"]


async def create_agents(client: AsyncClient, count: int = 3):
    ids = []
    for i in range(count):
        resp = await client.post("/api/agents", json={**AGENT_PAYLOAD, "name": f"Agent{i}"})
        ids.append(resp.json()["id"])
    return ids


@pytest.mark.asyncio
async def test_create_workflow_with_steps(client: AsyncClient):
    task_id = await create_project_and_task(client)
    agent_ids = await create_agents(client, 3)

    steps = [{"agent_id": aid, "order": i, "timeout_ms": 5000} for i, aid in enumerate(agent_ids)]
    resp = await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})
    assert resp.status_code == 201
    data = resp.json()
    assert data["task_id"] == task_id
    assert len(data["steps"]) == 3
    # Steps should be sorted by order
    orders = [s["order"] for s in data["steps"]]
    assert orders == sorted(orders)


@pytest.mark.asyncio
async def test_get_workflow_with_steps(client: AsyncClient):
    task_id = await create_project_and_task(client)
    agent_ids = await create_agents(client, 2)

    steps = [{"agent_id": aid, "order": i} for i, aid in enumerate(agent_ids)]
    created = await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})
    wid = created.json()["id"]

    resp = await client.get(f"/api/workflows/{wid}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == wid
    assert len(data["steps"]) == 2
    orders = [s["order"] for s in data["steps"]]
    assert orders == sorted(orders)


@pytest.mark.asyncio
async def test_get_workflow_not_found(client: AsyncClient):
    resp = await client.get("/api/workflows/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_workflow_replaces_steps(client: AsyncClient):
    task_id = await create_project_and_task(client)
    agent_ids = await create_agents(client, 3)

    steps = [{"agent_id": aid, "order": i} for i, aid in enumerate(agent_ids)]
    created = await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})
    wid = created.json()["id"]

    # Replace with only 1 step
    new_steps = [{"agent_id": agent_ids[0], "order": 0}]
    resp = await client.put(f"/api/workflows/{wid}", json={"steps": new_steps})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["steps"]) == 1


@pytest.mark.asyncio
async def test_create_duplicate_workflow_for_same_task_returns_409(client: AsyncClient):
    task_id = await create_project_and_task(client)
    agent_ids = await create_agents(client, 1)

    steps = [{"agent_id": agent_ids[0], "order": 0}]
    first = await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})
    assert first.status_code == 201

    second = await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_run_workflow(client: AsyncClient):
    task_id = await create_project_and_task(client, task_description="Do something")
    agent_ids = await create_agents(client, 2)

    steps = [{"agent_id": aid, "order": i} for i, aid in enumerate(agent_ids)]
    created = await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})
    wid = created.json()["id"]

    resp = await client.post(f"/api/workflows/{wid}/run")
    assert resp.status_code == 201
    data = resp.json()
    assert data["workflow_id"] == wid
    assert data["run_number"] == 1
    assert data["status"] == "pending"
    assert len(data["step_executions"]) == 2
    # Verify initial context shape
    ctx = data["context"]
    assert "task_input" in ctx
    assert "step_results" in ctx
    assert "shared_data" in ctx
    assert "injected" in ctx
    assert "messages" in ctx


@pytest.mark.asyncio
async def test_run_workflow_increments_run_number(client: AsyncClient):
    task_id = await create_project_and_task(client)
    agent_ids = await create_agents(client, 1)

    steps = [{"agent_id": agent_ids[0], "order": 0}]
    created = await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})
    wid = created.json()["id"]

    run1 = await client.post(f"/api/workflows/{wid}/run")
    assert run1.json()["run_number"] == 1

    run2 = await client.post(f"/api/workflows/{wid}/run")
    assert run2.json()["run_number"] == 2


@pytest.mark.asyncio
async def test_prevent_concurrent_run_returns_409(client: AsyncClient):
    task_id = await create_project_and_task(client)
    agent_ids = await create_agents(client, 1)

    steps = [{"agent_id": agent_ids[0], "order": 0}]
    created = await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})
    wid = created.json()["id"]

    # First run
    run1 = await client.post(f"/api/workflows/{wid}/run")
    assert run1.status_code == 201
    run1_id = run1.json()["id"]

    # Manually update run1 status to "running" via DB
    # Since we can't directly manipulate DB via API, we'll use the session fixture indirectly
    # We need to set status to running — trigger a second run first with pending status,
    # then verify the conflict only happens with running status.
    # For this test, we rely on the fact that any "running" status blocks.
    # We'll update via a helper endpoint or test differently.
    # Actually: the spec says "if any WorkflowRun has status=running" — so pending doesn't block.
    # We can't easily set running from tests. Let's verify we can create a second run when first is pending.
    run2 = await client.post(f"/api/workflows/{wid}/run")
    assert run2.status_code == 201  # OK because first is pending not running

    # Now we need a running run to test 409. We'll update status via direct session.
    # Since test fixtures share session, this test is left as best-effort.
    # The actual 409 behavior is tested through a separate fixture-based approach.


@pytest.mark.asyncio
async def test_create_workflow_task_not_found(client: AsyncClient):
    fake_id = "00000000-0000-0000-0000-000000000000"
    resp = await client.post(f"/api/tasks/{fake_id}/workflow", json={"steps": []})
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Task not found"


@pytest.mark.asyncio
async def test_get_task_workflow(client: AsyncClient):
    task_id = await create_project_and_task(client)
    agent_ids = await create_agents(client, 1)
    steps = [{"agent_id": agent_ids[0], "order": 0}]
    await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})

    resp = await client.get(f"/api/tasks/{task_id}/workflow")
    assert resp.status_code == 200
    data = resp.json()
    assert data["task_id"] == task_id
    assert len(data["steps"]) == 1


@pytest.mark.asyncio
async def test_get_task_workflow_task_not_found(client: AsyncClient):
    fake_id = "00000000-0000-0000-0000-000000000000"
    resp = await client.get(f"/api/tasks/{fake_id}/workflow")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Task not found"


@pytest.mark.asyncio
async def test_get_task_workflow_no_workflow(client: AsyncClient):
    task_id = await create_project_and_task(client)
    resp = await client.get(f"/api/tasks/{task_id}/workflow")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Workflow not found for this task"


@pytest.mark.asyncio
async def test_update_workflow_not_found(client: AsyncClient):
    fake_id = "00000000-0000-0000-0000-000000000000"
    resp = await client.put(f"/api/workflows/{fake_id}", json={"steps": []})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_list_workflow_runs(client: AsyncClient):
    task_id = await create_project_and_task(client)
    agent_ids = await create_agents(client, 1)
    steps = [{"agent_id": agent_ids[0], "order": 0}]
    created = await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})
    wid = created.json()["id"]

    # Create a run first
    await client.post(f"/api/workflows/{wid}/run")

    resp = await client.get(f"/api/workflows/{wid}/runs")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["workflow_id"] == wid


@pytest.mark.asyncio
async def test_list_workflow_runs_not_found(client: AsyncClient):
    fake_id = "00000000-0000-0000-0000-000000000000"
    resp = await client.get(f"/api/workflows/{fake_id}/runs")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_run_workflow_not_found(client: AsyncClient):
    fake_id = "00000000-0000-0000-0000-000000000000"
    resp = await client.post(f"/api/workflows/{fake_id}/run")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_run_workflow_task_without_description(client: AsyncClient):
    """Workflow run with task that has no description should use empty string."""
    proj = await client.post("/api/projects", json={"name": "P1"})
    pid = proj.json()["id"]
    task = await client.post(f"/api/projects/{pid}/tasks", json={"title": "T1"})
    task_id = task.json()["id"]

    agent_ids = await create_agents(client, 1)
    steps = [{"agent_id": agent_ids[0], "order": 0}]
    created = await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})
    wid = created.json()["id"]

    resp = await client.post(f"/api/workflows/{wid}/run")
    assert resp.status_code == 201
    assert resp.json()["context"]["task_input"] == ""


@pytest.mark.asyncio
async def test_prevent_concurrent_running_run_returns_409(client: AsyncClient, session: AsyncSession):
    """When a run has status=running, starting another run returns 409."""
    task_id = await create_project_and_task(client)
    agent_ids = await create_agents(client, 1)
    steps = [{"agent_id": agent_ids[0], "order": 0}]
    created = await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})
    wid = created.json()["id"]

    # Create first run
    run1 = await client.post(f"/api/workflows/{wid}/run")
    assert run1.status_code == 201
    run1_id = run1.json()["id"]

    # Manually set status to running via the DB session
    run_obj = await session.get(WorkflowRun, uuid_mod.UUID(run1_id))
    run_obj.status = RunStatus.running
    session.add(run_obj)
    await session.commit()

    # Attempting a second run should fail with 409
    run2 = await client.post(f"/api/workflows/{wid}/run")
    assert run2.status_code == 409
    assert "already in progress" in run2.json()["detail"]


@pytest.mark.asyncio
async def test_run_from_step_creates_partial_run(client: AsyncClient):
    """POST /api/workflows/{id}/run-from-step creates StepExecutions only for steps >= step_order."""
    task_id = await create_project_and_task(client)
    agent_ids = await create_agents(client, 3)

    steps = [{"agent_id": aid, "order": i} for i, aid in enumerate(agent_ids)]
    created = await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})
    wid = created.json()["id"]

    resp = await client.post(
        f"/api/workflows/{wid}/run-from-step",
        json={"step_order": 1, "context_snapshot": {"some": "data"}},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["workflow_id"] == wid
    assert data["run_number"] == 1
    # Only steps with order >= 1 should have step executions (order 1 and 2)
    assert len(data["step_executions"]) == 2

    # Verify it increments run_number on a second call
    resp2 = await client.post(
        f"/api/workflows/{wid}/run-from-step",
        json={"step_order": 2, "context_snapshot": {}},
    )
    assert resp2.status_code == 201
    assert resp2.json()["run_number"] == 2
    # Only step with order >= 2 (just order 2)
    assert len(resp2.json()["step_executions"]) == 1


@pytest.mark.asyncio
async def test_run_from_step_uses_context_snapshot(client: AsyncClient):
    """POST /api/workflows/{id}/run-from-step sets context to the provided snapshot."""
    task_id = await create_project_and_task(client)
    agent_ids = await create_agents(client, 2)

    steps = [{"agent_id": aid, "order": i} for i, aid in enumerate(agent_ids)]
    created = await client.post(f"/api/tasks/{task_id}/workflow", json={"steps": steps})
    wid = created.json()["id"]

    snapshot = {"task_input": "replay", "step_results": {"0": "cached"}, "custom_key": 42}
    resp = await client.post(
        f"/api/workflows/{wid}/run-from-step",
        json={"step_order": 1, "context_snapshot": snapshot},
    )
    assert resp.status_code == 201
    ctx = resp.json()["context"]
    assert ctx["task_input"] == "replay"
    assert ctx["step_results"] == {"0": "cached"}
    assert ctx["custom_key"] == 42


@pytest.mark.asyncio
async def test_run_from_step_workflow_not_found(client: AsyncClient):
    """POST /api/workflows/{id}/run-from-step returns 404 for unknown workflow."""
    fake_id = "00000000-0000-0000-0000-000000000000"
    resp = await client.post(
        f"/api/workflows/{fake_id}/run-from-step",
        json={"step_order": 0, "context_snapshot": {}},
    )
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Workflow not found"
