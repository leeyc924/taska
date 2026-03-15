# backend/tests/test_agents.py
import pytest
from httpx import AsyncClient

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


@pytest.mark.asyncio
async def test_create_agent(client: AsyncClient):
    resp = await client.post("/api/agents", json=AGENT_PAYLOAD)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Agent1"
    assert "id" in data
    assert "deleted_at" not in data


@pytest.mark.asyncio
async def test_list_agents(client: AsyncClient):
    await client.post("/api/agents", json={**AGENT_PAYLOAD, "name": "A1"})
    await client.post("/api/agents", json={**AGENT_PAYLOAD, "name": "A2"})
    resp = await client.get("/api/agents")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2


@pytest.mark.asyncio
async def test_get_agent(client: AsyncClient):
    created = await client.post("/api/agents", json=AGENT_PAYLOAD)
    aid = created.json()["id"]
    resp = await client.get(f"/api/agents/{aid}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Agent1"


@pytest.mark.asyncio
async def test_get_agent_not_found(client: AsyncClient):
    resp = await client.get("/api/agents/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_full_update_agent(client: AsyncClient):
    created = await client.post("/api/agents", json=AGENT_PAYLOAD)
    aid = created.json()["id"]
    updated_payload = {**AGENT_PAYLOAD, "name": "UpdatedAgent", "max_tokens": 8192}
    resp = await client.put(f"/api/agents/{aid}", json=updated_payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "UpdatedAgent"
    assert data["max_tokens"] == 8192


@pytest.mark.asyncio
async def test_soft_delete_agent(client: AsyncClient):
    created = await client.post("/api/agents", json=AGENT_PAYLOAD)
    aid = created.json()["id"]

    # Delete agent
    resp = await client.delete(f"/api/agents/{aid}")
    assert resp.status_code == 204

    # Should not appear in list
    list_resp = await client.get("/api/agents")
    assert list_resp.json()["total"] == 0

    # Should not be retrievable
    get_resp = await client.get(f"/api/agents/{aid}")
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_soft_delete_agent_not_found(client: AsyncClient):
    resp = await client.delete("/api/agents/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_agent_not_found(client: AsyncClient):
    resp = await client.put(
        "/api/agents/00000000-0000-0000-0000-000000000000",
        json=AGENT_PAYLOAD,
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_list_agents_pagination(client: AsyncClient):
    for i in range(5):
        await client.post("/api/agents", json={**AGENT_PAYLOAD, "name": f"A{i}"})
    resp = await client.get("/api/agents?page=2&limit=2")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 5
    assert len(data["items"]) == 2
