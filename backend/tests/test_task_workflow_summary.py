import pytest


@pytest.mark.asyncio
async def test_task_response_includes_workflow_summary(client):
    """Task 조회 시 workflow_summary 필드가 포함되어야 한다."""
    proj_res = await client.post("/api/projects", json={"name": "Test Project"})
    project_id = proj_res.json()["id"]

    task_res = await client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "Test Task", "description": "desc"},
    )
    task = task_res.json()

    assert "workflow_summary" in task
    assert task["workflow_summary"]["workflow_id"] is None
    assert task["workflow_summary"]["latest_run_id"] is None
    assert task["workflow_summary"]["latest_run_status"] is None


@pytest.mark.asyncio
async def test_task_list_includes_workflow_summary(client):
    """Task 목록 조회 시 각 Task에 workflow_summary 필드가 포함되어야 한다."""
    proj_res = await client.post("/api/projects", json={"name": "Test Project"})
    project_id = proj_res.json()["id"]

    await client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "Task 1"},
    )

    list_res = await client.get(f"/api/projects/{project_id}/tasks")
    items = list_res.json()["items"]

    assert len(items) == 1
    assert "workflow_summary" in items[0]
    assert items[0]["workflow_summary"]["workflow_id"] is None


@pytest.mark.asyncio
async def test_task_with_workflow_has_summary(client):
    """Workflow가 있는 Task는 workflow_summary에 workflow_id가 포함되어야 한다."""
    proj_res = await client.post("/api/projects", json={"name": "Test Project"})
    project_id = proj_res.json()["id"]

    task_res = await client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "Task with WF"},
    )
    task_id = task_res.json()["id"]

    agent_res = await client.post(
        "/api/agents",
        json={"name": "Test Agent", "system_prompt": "You are a test agent"},
    )
    agent_id = agent_res.json()["id"]

    wf_res = await client.post(
        f"/api/tasks/{task_id}/workflow",
        json={"steps": [{"agent_id": agent_id, "order": 1}]},
    )
    workflow_id = wf_res.json()["id"]

    get_res = await client.get(f"/api/tasks/{task_id}")
    task = get_res.json()

    assert task["workflow_summary"]["workflow_id"] == workflow_id
    assert task["workflow_summary"]["latest_run_id"] is None


@pytest.mark.asyncio
async def test_task_get_single_includes_workflow_summary(client):
    """단일 Task 조회도 workflow_summary가 포함되어야 한다."""
    proj_res = await client.post("/api/projects", json={"name": "P"})
    project_id = proj_res.json()["id"]

    task_res = await client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "T"},
    )
    task_id = task_res.json()["id"]

    get_res = await client.get(f"/api/tasks/{task_id}")
    task = get_res.json()

    assert "workflow_summary" in task
    assert task["workflow_summary"]["workflow_id"] is None


@pytest.mark.asyncio
async def test_task_update_includes_workflow_summary(client):
    """Task 업데이트 응답에도 workflow_summary가 포함되어야 한다."""
    proj_res = await client.post("/api/projects", json={"name": "P"})
    project_id = proj_res.json()["id"]

    task_res = await client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "T"},
    )
    task_id = task_res.json()["id"]

    patch_res = await client.patch(
        f"/api/tasks/{task_id}",
        json={"title": "Updated"},
    )
    task = patch_res.json()

    assert "workflow_summary" in task
    assert task["workflow_summary"]["workflow_id"] is None


@pytest.mark.asyncio
async def test_task_with_workflow_run_has_run_summary(client, session):
    """WorkflowRun이 있는 Task는 latest_run_id와 latest_run_status가 포함되어야 한다."""
    proj_res = await client.post("/api/projects", json={"name": "P"})
    project_id = proj_res.json()["id"]

    task_res = await client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "T"},
    )
    task_id = task_res.json()["id"]

    agent_res = await client.post(
        "/api/agents",
        json={"name": "A", "system_prompt": "test"},
    )
    agent_id = agent_res.json()["id"]

    wf_res = await client.post(
        f"/api/tasks/{task_id}/workflow",
        json={"steps": [{"agent_id": agent_id, "order": 1}]},
    )
    workflow_id = wf_res.json()["id"]

    # Start a run
    run_res = await client.post(f"/api/workflows/{workflow_id}/run")
    run_id = run_res.json()["id"]

    get_res = await client.get(f"/api/tasks/{task_id}")
    task = get_res.json()

    assert task["workflow_summary"]["workflow_id"] == workflow_id
    assert task["workflow_summary"]["latest_run_id"] == run_id
    assert task["workflow_summary"]["latest_run_status"] is not None
