import pytest
from httpx import AsyncClient


@pytest.fixture
async def parent_agent(client: AsyncClient) -> dict:
    resp = await client.post("/api/agents", json={
        "name": "Parent Agent",
        "system_prompt": "You are a parent agent.",
        "model": "claude-sonnet-4-6",
    })
    return resp.json()


@pytest.fixture
async def sub_agent(client: AsyncClient) -> dict:
    resp = await client.post("/api/agents", json={
        "name": "Sub Agent",
        "system_prompt": "You are a sub agent.",
        "model": "claude-sonnet-4-6",
    })
    return resp.json()


class TestAgentExecutionMode:
    async def test_create_agent_with_execution_mode(self, client: AsyncClient):
        resp = await client.post("/api/agents", json={
            "name": "Test Agent",
            "system_prompt": "test",
            "model": "claude-sonnet-4-6",
            "sub_agent_execution_mode": "parallel",
        })
        assert resp.status_code == 201
        assert resp.json()["sub_agent_execution_mode"] == "parallel"

    async def test_default_execution_mode_is_autonomous(self, client: AsyncClient):
        resp = await client.post("/api/agents", json={
            "name": "Test Agent",
            "system_prompt": "test",
            "model": "claude-sonnet-4-6",
        })
        assert resp.status_code == 201
        assert resp.json()["sub_agent_execution_mode"] == "autonomous"
