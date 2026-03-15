# backend/tests/test_tasks.py
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_task(client: AsyncClient):
    proj = await client.post("/api/projects", json={"name": "P1"})
    pid = proj.json()["id"]
    resp = await client.post(f"/api/projects/{pid}/tasks", json={"title": "T1", "description": "desc"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "T1"
    assert data["project_id"] == pid
    assert data["status"] == "pending"


@pytest.mark.asyncio
async def test_create_task_missing_project(client: AsyncClient):
    fake_id = "00000000-0000-0000-0000-000000000000"
    resp = await client.post(f"/api/projects/{fake_id}/tasks", json={"title": "T1"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_list_tasks(client: AsyncClient):
    proj = await client.post("/api/projects", json={"name": "P1"})
    pid = proj.json()["id"]
    await client.post(f"/api/projects/{pid}/tasks", json={"title": "T1"})
    await client.post(f"/api/projects/{pid}/tasks", json={"title": "T2"})
    resp = await client.get(f"/api/projects/{pid}/tasks")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2


@pytest.mark.asyncio
async def test_list_tasks_with_status_filter(client: AsyncClient):
    proj = await client.post("/api/projects", json={"name": "P1"})
    pid = proj.json()["id"]
    t1 = await client.post(f"/api/projects/{pid}/tasks", json={"title": "T1"})
    t1_id = t1.json()["id"]
    await client.post(f"/api/projects/{pid}/tasks", json={"title": "T2"})

    # Update T1 to running
    await client.patch(f"/api/tasks/{t1_id}", json={"status": "running"})

    resp = await client.get(f"/api/projects/{pid}/tasks?status=running")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["title"] == "T1"


@pytest.mark.asyncio
async def test_get_task(client: AsyncClient):
    proj = await client.post("/api/projects", json={"name": "P1"})
    pid = proj.json()["id"]
    created = await client.post(f"/api/projects/{pid}/tasks", json={"title": "T1"})
    tid = created.json()["id"]
    resp = await client.get(f"/api/tasks/{tid}")
    assert resp.status_code == 200
    assert resp.json()["title"] == "T1"


@pytest.mark.asyncio
async def test_get_task_not_found(client: AsyncClient):
    resp = await client.get("/api/tasks/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_task_status(client: AsyncClient):
    proj = await client.post("/api/projects", json={"name": "P1"})
    pid = proj.json()["id"]
    created = await client.post(f"/api/projects/{pid}/tasks", json={"title": "T1"})
    tid = created.json()["id"]
    resp = await client.patch(f"/api/tasks/{tid}", json={"status": "running"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "running"


@pytest.mark.asyncio
async def test_delete_task(client: AsyncClient):
    proj = await client.post("/api/projects", json={"name": "P1"})
    pid = proj.json()["id"]
    created = await client.post(f"/api/projects/{pid}/tasks", json={"title": "T1"})
    tid = created.json()["id"]
    resp = await client.delete(f"/api/tasks/{tid}")
    assert resp.status_code == 204
    resp = await client.get(f"/api/tasks/{tid}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_task_not_found(client: AsyncClient):
    resp = await client.delete("/api/tasks/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_task_not_found(client: AsyncClient):
    resp = await client.patch(
        "/api/tasks/00000000-0000-0000-0000-000000000000",
        json={"title": "X"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_list_tasks_pagination(client: AsyncClient):
    proj = await client.post("/api/projects", json={"name": "P1"})
    pid = proj.json()["id"]
    for i in range(5):
        await client.post(f"/api/projects/{pid}/tasks", json={"title": f"T{i}"})
    resp = await client.get(f"/api/projects/{pid}/tasks?page=2&limit=2")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 5
    assert len(data["items"]) == 2
