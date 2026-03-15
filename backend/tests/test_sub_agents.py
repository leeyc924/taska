import pytest
from httpx import AsyncClient

from app.services.agent_runner import AgentRunner


class TestAgentRunnerSubAgentPrompt:
    def test_build_sub_agent_prompt_with_configs(self):
        configs = [
            {
                "name": "researcher",
                "description": "Research agent",
                "max_calls": 5,
                "timeout_seconds": 120,
                "condition": "when research is needed",
            },
            {
                "name": "coder",
                "description": "Code writing agent",
                "max_calls": 10,
                "timeout_seconds": 300,
                "condition": None,
            },
        ]
        result = AgentRunner.build_sub_agent_prompt(configs)
        assert "## Available SubAgents" in result
        assert "**researcher**" in result
        assert "max 5 calls" in result
        assert "timeout 120s" in result
        assert 'Condition for "researcher"' in result
        assert "**coder**" in result
        assert "when research is needed" in result
        # coder has no condition, should not appear in conditions
        assert 'Condition for "coder"' not in result

    def test_build_sub_agent_prompt_empty(self):
        result = AgentRunner.build_sub_agent_prompt([])
        assert result == ""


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


class TestSubAgentCRUD:
    async def test_list_sub_agents_empty(self, client: AsyncClient, parent_agent: dict):
        resp = await client.get(f"/api/agents/{parent_agent['id']}/sub-agents")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_add_sub_agent(self, client: AsyncClient, parent_agent: dict, sub_agent: dict):
        resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["sub_agent_id"] == sub_agent["id"]
        assert data["sub_agent_name"] == "Sub Agent"
        assert data["priority"] == 0
        assert data["max_calls"] == 10
        assert data["timeout_seconds"] == 300

    async def test_list_sub_agents_after_add(
        self, client: AsyncClient, parent_agent: dict, sub_agent: dict
    ):
        await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        resp = await client.get(f"/api/agents/{parent_agent['id']}/sub-agents")
        assert resp.status_code == 200
        items = resp.json()
        assert len(items) == 1
        assert items[0]["sub_agent_id"] == sub_agent["id"]

    async def test_update_sub_agent(
        self, client: AsyncClient, parent_agent: dict, sub_agent: dict
    ):
        await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        resp = await client.patch(
            f"/api/agents/{parent_agent['id']}/sub-agents/{sub_agent['id']}",
            json={"max_calls": 20, "timeout_seconds": 600},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["max_calls"] == 20
        assert data["timeout_seconds"] == 600

    async def test_remove_sub_agent(
        self, client: AsyncClient, parent_agent: dict, sub_agent: dict
    ):
        await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        resp = await client.delete(
            f"/api/agents/{parent_agent['id']}/sub-agents/{sub_agent['id']}"
        )
        assert resp.status_code == 204

        list_resp = await client.get(f"/api/agents/{parent_agent['id']}/sub-agents")
        assert list_resp.json() == []

    async def test_priority_auto_increments(
        self, client: AsyncClient, parent_agent: dict
    ):
        agents = []
        for i in range(3):
            r = await client.post("/api/agents", json={
                "name": f"Agent {i}",
                "system_prompt": f"prompt {i}",
                "model": "claude-sonnet-4-6",
            })
            agents.append(r.json())

        for i, agent in enumerate(agents):
            resp = await client.post(
                f"/api/agents/{parent_agent['id']}/sub-agents",
                json={"sub_agent_id": agent["id"]},
            )
            assert resp.status_code == 201
            assert resp.json()["priority"] == i


class TestSubAgentValidation:
    async def test_cannot_add_self_as_sub_agent(
        self, client: AsyncClient, parent_agent: dict
    ):
        resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": parent_agent["id"]},
        )
        assert resp.status_code == 400
        assert "self" in resp.json()["detail"].lower()

    async def test_cannot_add_duplicate_sub_agent(
        self, client: AsyncClient, parent_agent: dict, sub_agent: dict
    ):
        await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        assert resp.status_code == 409

    async def test_cannot_add_parent_as_sub_agent(self, client: AsyncClient):
        """An agent that already has sub-agents cannot become a sub-agent of another."""
        # grandparent has sub-agent → parent
        grandparent_resp = await client.post("/api/agents", json={
            "name": "Grandparent",
            "system_prompt": "grandparent",
            "model": "claude-sonnet-4-6",
        })
        grandparent = grandparent_resp.json()

        child_resp = await client.post("/api/agents", json={
            "name": "Child",
            "system_prompt": "child",
            "model": "claude-sonnet-4-6",
        })
        child = child_resp.json()

        # grandparent has child as sub-agent
        await client.post(
            f"/api/agents/{grandparent['id']}/sub-agents",
            json={"sub_agent_id": child["id"]},
        )

        # Now try to make grandparent a sub-agent of another agent
        another_resp = await client.post("/api/agents", json={
            "name": "Another",
            "system_prompt": "another",
            "model": "claude-sonnet-4-6",
        })
        another = another_resp.json()

        resp = await client.post(
            f"/api/agents/{another['id']}/sub-agents",
            json={"sub_agent_id": grandparent["id"]},
        )
        assert resp.status_code == 400
        assert "already has sub-agents" in resp.json()["detail"]

    async def test_sub_agent_cannot_have_sub_agents(self, client: AsyncClient):
        """An agent that IS a sub-agent cannot become a parent (have its own sub-agents)."""
        parent_resp = await client.post("/api/agents", json={
            "name": "Parent",
            "system_prompt": "parent",
            "model": "claude-sonnet-4-6",
        })
        parent = parent_resp.json()

        middle_resp = await client.post("/api/agents", json={
            "name": "Middle",
            "system_prompt": "middle",
            "model": "claude-sonnet-4-6",
        })
        middle = middle_resp.json()

        leaf_resp = await client.post("/api/agents", json={
            "name": "Leaf",
            "system_prompt": "leaf",
            "model": "claude-sonnet-4-6",
        })
        leaf = leaf_resp.json()

        # parent has middle as sub-agent
        await client.post(
            f"/api/agents/{parent['id']}/sub-agents",
            json={"sub_agent_id": middle["id"]},
        )

        # Now try to add leaf as a sub-agent of middle (middle is already a sub)
        resp = await client.post(
            f"/api/agents/{middle['id']}/sub-agents",
            json={"sub_agent_id": leaf["id"]},
        )
        assert resp.status_code == 400
        assert "already a sub-agent" in resp.json()["detail"]

    async def test_cannot_add_deleted_agent_as_sub(
        self, client: AsyncClient, parent_agent: dict
    ):
        to_delete_resp = await client.post("/api/agents", json={
            "name": "To Delete",
            "system_prompt": "will be deleted",
            "model": "claude-sonnet-4-6",
        })
        to_delete = to_delete_resp.json()

        await client.delete(f"/api/agents/{to_delete['id']}")

        resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": to_delete["id"]},
        )
        assert resp.status_code == 404

    async def test_max_calls_validation(
        self, client: AsyncClient, parent_agent: dict, sub_agent: dict
    ):
        resp_zero = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"], "max_calls": 0},
        )
        assert resp_zero.status_code == 422

        resp_over = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"], "max_calls": 101},
        )
        assert resp_over.status_code == 422

    async def test_timeout_validation(
        self, client: AsyncClient, parent_agent: dict, sub_agent: dict
    ):
        resp_zero = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"], "timeout_seconds": 0},
        )
        assert resp_zero.status_code == 422

        resp_over = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"], "timeout_seconds": 3601},
        )
        assert resp_over.status_code == 422

    async def test_soft_delete_parent_cascades_to_relations(
        self, client: AsyncClient, parent_agent: dict, sub_agent: dict
    ):
        # Register sub_agent under parent_agent
        add_resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        assert add_resp.status_code == 201

        # Soft-delete the parent agent
        del_resp = await client.delete(f"/api/agents/{parent_agent['id']}")
        assert del_resp.status_code == 204

        # Create a new parent and verify sub_agent can be re-used (relationship was soft-deleted)
        new_parent_resp = await client.post("/api/agents", json={
            "name": "New Parent",
            "system_prompt": "new parent",
            "model": "claude-sonnet-4-6",
        })
        new_parent = new_parent_resp.json()

        reuse_resp = await client.post(
            f"/api/agents/{new_parent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        assert reuse_resp.status_code == 201


class TestGetAgentIncludesSubAgents:
    async def test_get_agent_includes_sub_agents(
        self, client: AsyncClient, parent_agent: dict, sub_agent: dict
    ):
        await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        resp = await client.get(f"/api/agents/{parent_agent['id']}")
        assert resp.status_code == 200
        data = resp.json()
        assert "sub_agents" in data
        assert len(data["sub_agents"]) == 1
        assert data["sub_agents"][0]["sub_agent_id"] == sub_agent["id"]
        assert data["sub_agents"][0]["sub_agent_name"] == "Sub Agent"

    async def test_get_agent_without_sub_agents(
        self, client: AsyncClient, parent_agent: dict
    ):
        resp = await client.get(f"/api/agents/{parent_agent['id']}")
        assert resp.status_code == 200
        data = resp.json()
        assert "sub_agents" in data
        assert data["sub_agents"] == []


class TestReorder:
    async def test_reorder_sub_agents(self, client: AsyncClient, parent_agent: dict):
        agents = []
        for i in range(3):
            r = await client.post("/api/agents", json={
                "name": f"Reorder Agent {i}",
                "system_prompt": f"prompt {i}",
                "model": "claude-sonnet-4-6",
            })
            agents.append(r.json())

        for agent in agents:
            await client.post(
                f"/api/agents/{parent_agent['id']}/sub-agents",
                json={"sub_agent_id": agent["id"]},
            )

        # Verify original order
        list_resp = await client.get(f"/api/agents/{parent_agent['id']}/sub-agents")
        original = [item["sub_agent_id"] for item in list_resp.json()]
        assert original == [a["id"] for a in agents]

        # Reorder in reverse
        reversed_ids = [a["id"] for a in reversed(agents)]
        reorder_resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents/reorder",
            json={"ordered_sub_agent_ids": reversed_ids},
        )
        assert reorder_resp.status_code == 200

        # Verify new order
        list_after = await client.get(f"/api/agents/{parent_agent['id']}/sub-agents")
        new_order = [item["sub_agent_id"] for item in list_after.json()]
        assert new_order == reversed_ids
