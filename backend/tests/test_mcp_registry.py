# backend/tests/test_mcp_registry.py
import pytest
from httpx import AsyncClient


MCP_SERVER_PAYLOAD = {
    "name": "test-mcp-server",
    "registry_id": "registry-123",
    "config": {"api_key": "test-key"},
}


@pytest.mark.asyncio
async def test_search_returns_results(client: AsyncClient):
    resp = await client.get("/api/mcp-registry/search?q=github")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) > 0
    result = data[0]
    assert "registry_id" in result
    assert "name" in result
    assert "description" in result
    assert "url" in result


@pytest.mark.asyncio
async def test_search_empty_query(client: AsyncClient):
    resp = await client.get("/api/mcp-registry/search?q=")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) == 0


@pytest.mark.asyncio
async def test_install_server(client: AsyncClient):
    resp = await client.post("/api/mcp-servers", json=MCP_SERVER_PAYLOAD)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "test-mcp-server"
    assert data["registry_id"] == "registry-123"
    assert data["config"] == {"api_key": "test-key"}
    assert "id" in data
    assert "installed_at" in data


@pytest.mark.asyncio
async def test_install_server_minimal(client: AsyncClient):
    resp = await client.post("/api/mcp-servers", json={"name": "minimal-server"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "minimal-server"
    assert data["registry_id"] is None
    assert data["config"] == {}


@pytest.mark.asyncio
async def test_list_installed_servers(client: AsyncClient):
    await client.post("/api/mcp-servers", json={**MCP_SERVER_PAYLOAD, "name": "S1"})
    await client.post("/api/mcp-servers", json={**MCP_SERVER_PAYLOAD, "name": "S2"})
    resp = await client.get("/api/mcp-servers")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) == 2
    names = {s["name"] for s in data}
    assert names == {"S1", "S2"}


@pytest.mark.asyncio
async def test_delete_server(client: AsyncClient):
    created = await client.post("/api/mcp-servers", json=MCP_SERVER_PAYLOAD)
    server_id = created.json()["id"]

    resp = await client.delete(f"/api/mcp-servers/{server_id}")
    assert resp.status_code == 204

    # Verify it's gone
    list_resp = await client.get("/api/mcp-servers")
    assert len(list_resp.json()) == 0


@pytest.mark.asyncio
async def test_delete_server_not_found(client: AsyncClient):
    resp = await client.delete("/api/mcp-servers/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404
