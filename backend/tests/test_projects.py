# backend/tests/test_projects.py
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_project(client: AsyncClient):
    resp = await client.post("/api/projects", json={"name": "My Project", "description": "test"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "My Project"
    assert data["task_count"] == 0
    assert data["running_count"] == 0
    assert "id" in data


@pytest.mark.asyncio
async def test_list_projects(client: AsyncClient):
    await client.post("/api/projects", json={"name": "P1"})
    await client.post("/api/projects", json={"name": "P2"})
    resp = await client.get("/api/projects")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2


@pytest.mark.asyncio
async def test_list_projects_with_sort(client: AsyncClient):
    await client.post("/api/projects", json={"name": "Alpha"})
    await client.post("/api/projects", json={"name": "Beta"})
    resp = await client.get("/api/projects?sort=name:asc")
    assert resp.status_code == 200
    data = resp.json()
    assert data["items"][0]["name"] == "Alpha"
    assert data["items"][1]["name"] == "Beta"


@pytest.mark.asyncio
async def test_list_projects_with_task_counts(client: AsyncClient):
    proj = await client.post("/api/projects", json={"name": "P1"})
    pid = proj.json()["id"]
    t1 = await client.post(f"/api/projects/{pid}/tasks", json={"title": "T1"})
    t1_id = t1.json()["id"]
    await client.post(f"/api/projects/{pid}/tasks", json={"title": "T2"})
    # Set T1 to running
    await client.patch(f"/api/tasks/{t1_id}", json={"status": "running"})

    resp = await client.get("/api/projects")
    data = resp.json()
    assert data["items"][0]["task_count"] == 2
    assert data["items"][0]["running_count"] == 1


@pytest.mark.asyncio
async def test_list_projects_pagination(client: AsyncClient):
    for i in range(5):
        await client.post("/api/projects", json={"name": f"P{i}"})
    resp = await client.get("/api/projects?page=2&limit=2")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 5
    assert len(data["items"]) == 2
    assert data["page"] == 2
    assert data["limit"] == 2


@pytest.mark.asyncio
async def test_get_project(client: AsyncClient):
    create_resp = await client.post("/api/projects", json={"name": "P1"})
    pid = create_resp.json()["id"]
    resp = await client.get(f"/api/projects/{pid}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "P1"


@pytest.mark.asyncio
async def test_get_project_not_found(client: AsyncClient):
    resp = await client.get("/api/projects/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_project(client: AsyncClient):
    create_resp = await client.post("/api/projects", json={"name": "P1"})
    pid = create_resp.json()["id"]
    resp = await client.patch(f"/api/projects/{pid}", json={"name": "Updated"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "Updated"


@pytest.mark.asyncio
async def test_update_project_not_found(client: AsyncClient):
    resp = await client.patch(
        "/api/projects/00000000-0000-0000-0000-000000000000",
        json={"name": "X"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_project(client: AsyncClient):
    create_resp = await client.post("/api/projects", json={"name": "P1"})
    pid = create_resp.json()["id"]
    resp = await client.delete(f"/api/projects/{pid}")
    assert resp.status_code == 204
    resp = await client.get(f"/api/projects/{pid}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_project_not_found(client: AsyncClient):
    resp = await client.delete("/api/projects/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404
