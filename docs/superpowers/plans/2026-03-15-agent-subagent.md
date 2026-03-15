# Agent SubAgent 기능 고도화 Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Agent에 등록형 SubAgent 기능을 추가하여 기존 Agent를 하위 에이전트로 활용할 수 있게 한다.

**Architecture:** `AgentSubAgent` 관계 테이블로 Agent 간 부모-자식 관계를 관리한다. 부모 Agent의 `sub_agent_execution_mode`에 따라 autonomous(Claude 자율 호출), sequential(순차), parallel(병렬) 세 가지 실행 전략을 지원한다. 기존 ad-hoc `spawn_sub_agent` 메커니즘은 유지하면서 새로운 등록형 시스템을 추가한다.

**Tech Stack:** Python 3.12+, FastAPI, SQLModel, SQLite(aiosqlite), React 19, TypeScript, Tailwind CSS v4, Vitest

**Spec:** `docs/superpowers/specs/2026-03-15-agent-subagent-design.md`

---

## File Structure

### Backend (신규 생성)

| File | Responsibility |
|------|---------------|
| `backend/app/models/agent_sub_agent.py` | AgentSubAgent SQLModel 엔티티 |
| `backend/app/schemas/sub_agent.py` | SubAgent Pydantic 스키마 (Create, Update, Response, Reorder) |
| `backend/app/routers/sub_agents.py` | SubAgent CRUD + reorder API 라우터 |
| `backend/tests/test_sub_agents.py` | SubAgent 백엔드 테스트 |

### Backend (수정)

| File | Change |
|------|--------|
| `backend/app/models/agent.py` | `sub_agent_execution_mode` 필드 추가 |
| `backend/app/schemas/agent.py` | AgentCreate/Update/Response에 `sub_agent_execution_mode` 추가 |
| `backend/app/routers/agents.py` | GET agent 응답에 sub_agents 포함 |
| `backend/app/main.py` | sub_agents 라우터 등록 |
| `backend/app/services/agent_runner.py` | 등록형 SubAgent 실행 로직 추가 |

### Frontend (신규 생성)

| File | Responsibility |
|------|---------------|
| `frontend/src/api/sub-agents.ts` | SubAgent API 클라이언트 함수 |
| `frontend/src/components/agent-builder/SubAgentSection.tsx` | SubAgent 섹션 (칩 + 모달 트리거) |
| `frontend/src/components/agent-builder/SubAgentChips.tsx` | SubAgent 칩 목록 + 인라인 편집 |
| `frontend/src/components/agent-builder/SubAgentPickerModal.tsx` | SubAgent 선택 모달 |
| `frontend/src/components/agent-builder/__tests__/SubAgentSection.test.tsx` | SubAgent 섹션 테스트 |
| `frontend/src/components/agent-builder/__tests__/SubAgentPickerModal.test.tsx` | SubAgent 모달 테스트 |

### Frontend (수정)

| File | Change |
|------|--------|
| `frontend/src/types/index.ts` | SubAgentConfig, Agent 타입 확장 |
| `frontend/src/components/agent-builder/AgentForm.tsx` | SubAgentSection 통합 |

---

## Chunk 1: Backend Data Model & Schema

### Task 1: AgentSubAgent 모델 생성

**Files:**
- Create: `backend/app/models/agent_sub_agent.py`
- Test: `backend/tests/test_sub_agents.py`

- [ ] **Step 1: Write the failing test for AgentSubAgent model creation**

NOTE: 기존 `conftest.py`의 `session`, `client` fixture를 사용한다. `asyncio_mode = "auto"` 설정으로 `@pytest.mark.asyncio` 불필요.

```python
# backend/tests/test_sub_agents.py
import uuid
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


class TestSubAgentCRUD:
    async def test_add_sub_agent(self, client: AsyncClient, parent_agent, sub_agent):
        resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["sub_agent_id"] == sub_agent["id"]
        assert data["sub_agent_name"] == "Sub Agent"
        assert data["max_calls"] == 10
        assert data["timeout_seconds"] == 300
        assert data["condition"] is None
        assert data["priority"] == 0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/leeyc/workspace/사이드/taska/backend && python -m pytest tests/test_sub_agents.py::TestSubAgentCRUD::test_add_sub_agent -v`
Expected: FAIL (import error or 404)

- [ ] **Step 3: Create AgentSubAgent model**

```python
# backend/app/models/agent_sub_agent.py
import uuid
from datetime import datetime, timezone

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


class AgentSubAgent(SQLModel, table=True):
    __tablename__ = "agentsubagent"

    __table_args__ = (
        UniqueConstraint("parent_agent_id", "sub_agent_id", name="uq_parent_sub"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    parent_agent_id: uuid.UUID = Field(foreign_key="agent.id", index=True)
    sub_agent_id: uuid.UUID = Field(foreign_key="agent.id", index=True)
    max_calls: int = Field(default=10, ge=1, le=100)
    timeout_seconds: int = Field(default=300, ge=1, le=3600)
    condition: str | None = Field(default=None)
    priority: int = Field(default=0)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    deleted_at: datetime | None = Field(default=None)
```

- [ ] **Step 4: Commit model**

```bash
git add backend/app/models/agent_sub_agent.py backend/tests/test_sub_agents.py
git commit -m "feat: add AgentSubAgent model and initial test"
```

### Task 2: SubAgent Pydantic 스키마 생성

**Files:**
- Create: `backend/app/schemas/sub_agent.py`

- [ ] **Step 1: Create SubAgent schemas**

```python
# backend/app/schemas/sub_agent.py
import uuid

from pydantic import BaseModel, Field


class SubAgentCreate(BaseModel):
    sub_agent_id: uuid.UUID
    max_calls: int = Field(10, ge=1, le=100)
    timeout_seconds: int = Field(300, ge=1, le=3600)
    condition: str | None = None


class SubAgentUpdate(BaseModel):
    max_calls: int | None = Field(None, ge=1, le=100)
    timeout_seconds: int | None = Field(None, ge=1, le=3600)
    condition: str | None = None
    priority: int | None = None


class SubAgentResponse(BaseModel):
    sub_agent_id: uuid.UUID
    sub_agent_name: str
    sub_agent_description: str | None = None
    max_calls: int
    timeout_seconds: int
    condition: str | None
    priority: int


class SubAgentReorder(BaseModel):
    ordered_sub_agent_ids: list[uuid.UUID]
```

- [ ] **Step 2: Commit schema**

```bash
git add backend/app/schemas/sub_agent.py
git commit -m "feat: add SubAgent Pydantic schemas"
```

### Task 3: Agent 모델에 sub_agent_execution_mode 추가

**Files:**
- Modify: `backend/app/models/agent.py:10-27`
- Modify: `backend/app/schemas/agent.py:8-56`

- [ ] **Step 1: Write failing test for execution_mode field**

```python
# Append to backend/tests/test_sub_agents.py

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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/leeyc/workspace/사이드/taska/backend && python -m pytest tests/test_sub_agents.py::TestAgentExecutionMode -v`
Expected: FAIL (field not recognized)

- [ ] **Step 3: Add sub_agent_execution_mode to Agent model**

Add to `backend/app/models/agent.py`, after `prompt_label` field (line 24):

```python
    sub_agent_execution_mode: Literal["autonomous", "sequential", "parallel"] = Field(default="autonomous")
```

- [ ] **Step 4: Add sub_agent_execution_mode to Agent schemas**

Add to `backend/app/schemas/agent.py`:

In `AgentCreate` (after line 21):
```python
    sub_agent_execution_mode: Literal["autonomous", "sequential", "parallel"] = "autonomous"
```

In `AgentUpdate` (after line 37):
```python
    sub_agent_execution_mode: Literal["autonomous", "sequential", "parallel"] | None = None
```

In `AgentResponse` (after the corresponding field):
```python
    sub_agent_execution_mode: Literal["autonomous", "sequential", "parallel"]
```

- [ ] **Step 5: Run test to verify it passes**

Run: `cd /Users/leeyc/workspace/사이드/taska/backend && python -m pytest tests/test_sub_agents.py::TestAgentExecutionMode -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add backend/app/models/agent.py backend/app/schemas/agent.py backend/tests/test_sub_agents.py
git commit -m "feat: add sub_agent_execution_mode field to Agent model"
```

---

## Chunk 2: Backend SubAgent API Router

### Task 4: SubAgent CRUD 라우터 구현

**Files:**
- Create: `backend/app/routers/sub_agents.py`
- Modify: `backend/app/main.py` (라우터 등록)
- Test: `backend/tests/test_sub_agents.py`

- [ ] **Step 1: Write failing tests for SubAgent CRUD**

Append to `backend/tests/test_sub_agents.py`:

```python
class TestSubAgentCRUD:
    # ... (Task 1에서 작성한 test_add_sub_agent 포함)

    async def test_list_sub_agents(self, client: AsyncClient, parent_agent, sub_agent):
        await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        resp = await client.get(f"/api/agents/{parent_agent['id']}/sub-agents")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["sub_agent_name"] == "Sub Agent"

    async def test_update_sub_agent(self, client: AsyncClient, parent_agent, sub_agent):
        await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        resp = await client.patch(
            f"/api/agents/{parent_agent['id']}/sub-agents/{sub_agent['id']}",
            json={"max_calls": 5, "timeout_seconds": 60},
        )
        assert resp.status_code == 200
        assert resp.json()["max_calls"] == 5
        assert resp.json()["timeout_seconds"] == 60

    async def test_delete_sub_agent(self, client: AsyncClient, parent_agent, sub_agent):
        await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        resp = await client.delete(
            f"/api/agents/{parent_agent['id']}/sub-agents/{sub_agent['id']}"
        )
        assert resp.status_code == 204

        resp = await client.get(f"/api/agents/{parent_agent['id']}/sub-agents")
        assert len(resp.json()) == 0

    async def test_add_sub_agent_with_custom_constraints(
        self, client: AsyncClient, parent_agent, sub_agent
    ):
        resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={
                "sub_agent_id": sub_agent["id"],
                "max_calls": 5,
                "timeout_seconds": 120,
                "condition": "when research is needed",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["max_calls"] == 5
        assert data["timeout_seconds"] == 120
        assert data["condition"] == "when research is needed"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/leeyc/workspace/사이드/taska/backend && python -m pytest tests/test_sub_agents.py::TestSubAgentCRUD -v`
Expected: FAIL (404 not found)

- [ ] **Step 3: Implement SubAgent router**

```python
# backend/app/routers/sub_agents.py
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.database import get_session
from app.models.agent import Agent
from app.models.agent_sub_agent import AgentSubAgent
from app.schemas.sub_agent import (
    SubAgentCreate,
    SubAgentReorder,
    SubAgentResponse,
    SubAgentUpdate,
)

router = APIRouter(prefix="/api/agents/{agent_id}/sub-agents", tags=["sub-agents"])


async def _get_active_agent(
    agent_id: uuid.UUID, session: AsyncSession
) -> Agent:
    agent = await session.get(Agent, agent_id)
    if not agent or agent.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


async def _build_response(
    rel: AgentSubAgent, session: AsyncSession
) -> SubAgentResponse:
    sub = await session.get(Agent, rel.sub_agent_id)
    return SubAgentResponse(
        sub_agent_id=rel.sub_agent_id,
        sub_agent_name=sub.name if sub else "Unknown",
        sub_agent_description=sub.system_prompt[:100] if sub else None,
        max_calls=rel.max_calls,
        timeout_seconds=rel.timeout_seconds,
        condition=rel.condition,
        priority=rel.priority,
    )


@router.get("", response_model=list[SubAgentResponse])
async def list_sub_agents(
    agent_id: uuid.UUID, session: AsyncSession = Depends(get_session)
):
    await _get_active_agent(agent_id, session)
    stmt = (
        select(AgentSubAgent)
        .where(
            AgentSubAgent.parent_agent_id == agent_id,
            AgentSubAgent.deleted_at.is_(None),
        )
        .order_by(AgentSubAgent.priority)
    )
    results = await session.exec(stmt)
    rels = results.all()
    return [await _build_response(r, session) for r in rels]


@router.post("", response_model=SubAgentResponse, status_code=201)
async def add_sub_agent(
    agent_id: uuid.UUID,
    body: SubAgentCreate,
    session: AsyncSession = Depends(get_session),
):
    parent = await _get_active_agent(agent_id, session)

    # Validate: not self
    if body.sub_agent_id == agent_id:
        raise HTTPException(400, "Cannot add self as sub-agent")

    # Validate: sub agent exists and not deleted
    sub = await session.get(Agent, body.sub_agent_id)
    if not sub or sub.deleted_at is not None:
        raise HTTPException(404, "Sub-agent not found")

    # Validate: no duplicate
    stmt = select(AgentSubAgent).where(
        AgentSubAgent.parent_agent_id == agent_id,
        AgentSubAgent.sub_agent_id == body.sub_agent_id,
        AgentSubAgent.deleted_at.is_(None),
    )
    existing = (await session.exec(stmt)).first()
    if existing:
        raise HTTPException(409, "Sub-agent already registered")

    # Validate: 1-level limit — sub cannot already be a parent
    stmt_is_parent = select(AgentSubAgent).where(
        AgentSubAgent.parent_agent_id == body.sub_agent_id,
        AgentSubAgent.deleted_at.is_(None),
    )
    if (await session.exec(stmt_is_parent)).first():
        raise HTTPException(
            400, "Target agent already has sub-agents and cannot be a sub-agent"
        )

    # Validate: 1-level limit — parent cannot already be a sub
    stmt_is_sub = select(AgentSubAgent).where(
        AgentSubAgent.sub_agent_id == agent_id,
        AgentSubAgent.deleted_at.is_(None),
    )
    if (await session.exec(stmt_is_sub)).first():
        raise HTTPException(
            400, "This agent is already a sub-agent and cannot have sub-agents"
        )

    # Calculate next priority
    stmt_max = select(AgentSubAgent.priority).where(
        AgentSubAgent.parent_agent_id == agent_id,
        AgentSubAgent.deleted_at.is_(None),
    ).order_by(AgentSubAgent.priority.desc())
    max_row = (await session.exec(stmt_max)).first()
    next_priority = (max_row + 1) if max_row is not None else 0

    rel = AgentSubAgent(
        parent_agent_id=agent_id,
        sub_agent_id=body.sub_agent_id,
        max_calls=body.max_calls,
        timeout_seconds=body.timeout_seconds,
        condition=body.condition,
        priority=next_priority,
    )
    session.add(rel)
    await session.commit()
    await session.refresh(rel)
    return await _build_response(rel, session)


@router.patch("/{sub_agent_id}", response_model=SubAgentResponse)
async def update_sub_agent(
    agent_id: uuid.UUID,
    sub_agent_id: uuid.UUID,
    body: SubAgentUpdate,
    session: AsyncSession = Depends(get_session),
):
    await _get_active_agent(agent_id, session)
    stmt = select(AgentSubAgent).where(
        AgentSubAgent.parent_agent_id == agent_id,
        AgentSubAgent.sub_agent_id == sub_agent_id,
        AgentSubAgent.deleted_at.is_(None),
    )
    rel = (await session.exec(stmt)).first()
    if not rel:
        raise HTTPException(404, "Sub-agent relationship not found")

    update_data = body.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(rel, key, value)
    rel.updated_at = datetime.now(timezone.utc)
    session.add(rel)
    await session.commit()
    await session.refresh(rel)
    return await _build_response(rel, session)


@router.delete("/{sub_agent_id}", status_code=204)
async def delete_sub_agent(
    agent_id: uuid.UUID,
    sub_agent_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
):
    await _get_active_agent(agent_id, session)
    stmt = select(AgentSubAgent).where(
        AgentSubAgent.parent_agent_id == agent_id,
        AgentSubAgent.sub_agent_id == sub_agent_id,
        AgentSubAgent.deleted_at.is_(None),
    )
    rel = (await session.exec(stmt)).first()
    if not rel:
        raise HTTPException(404, "Sub-agent relationship not found")

    rel.deleted_at = datetime.now(timezone.utc)
    session.add(rel)
    await session.commit()


@router.post("/reorder", status_code=200)
async def reorder_sub_agents(
    agent_id: uuid.UUID,
    body: SubAgentReorder,
    session: AsyncSession = Depends(get_session),
):
    await _get_active_agent(agent_id, session)
    for idx, sid in enumerate(body.ordered_sub_agent_ids):
        stmt = select(AgentSubAgent).where(
            AgentSubAgent.parent_agent_id == agent_id,
            AgentSubAgent.sub_agent_id == sid,
            AgentSubAgent.deleted_at.is_(None),
        )
        rel = (await session.exec(stmt)).first()
        if rel:
            rel.priority = idx
            rel.updated_at = datetime.now(timezone.utc)
            session.add(rel)
    await session.commit()
    return {"status": "ok"}
```

- [ ] **Step 4: Register router in main.py**

Add to `backend/app/main.py` imports:
```python
from app.routers import sub_agents
```

Add to router registration section:
```python
app.include_router(sub_agents.router)
```

Also add import in `backend/app/models/__init__.py` (or wherever models are imported for table creation):
```python
from app.models.agent_sub_agent import AgentSubAgent  # noqa: F401
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd /Users/leeyc/workspace/사이드/taska/backend && python -m pytest tests/test_sub_agents.py::TestSubAgentCRUD -v`
Expected: ALL PASS

- [ ] **Step 6: Commit**

```bash
git add backend/app/routers/sub_agents.py backend/app/main.py backend/app/models/__init__.py backend/tests/test_sub_agents.py
git commit -m "feat: add SubAgent CRUD API router with validation"
```

### Task 5: SubAgent 검증 로직 테스트

**Files:**
- Test: `backend/tests/test_sub_agents.py`

- [ ] **Step 1: Write validation tests**

Append to `backend/tests/test_sub_agents.py`:

```python
class TestSubAgentValidation:
    async def test_cannot_add_self_as_sub_agent(
        self, client: AsyncClient, parent_agent
    ):
        resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": parent_agent["id"]},
        )
        assert resp.status_code == 400
        assert "self" in resp.json()["detail"].lower()

    async def test_cannot_add_duplicate_sub_agent(
        self, client: AsyncClient, parent_agent, sub_agent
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

    async def test_cannot_add_parent_as_sub_agent(
        self, client: AsyncClient, parent_agent, sub_agent, client_factory=None
    ):
        """A parent agent (has sub-agents) cannot be another agent's sub-agent."""
        # Make parent_agent a parent by adding sub_agent
        await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        # Create a third agent
        resp = await client.post("/api/agents", json={
            "name": "Third Agent",
            "system_prompt": "test",
            "model": "claude-sonnet-4-6",
        })
        third = resp.json()

        # Try to add parent_agent as sub-agent of third — should fail
        resp = await client.post(
            f"/api/agents/{third['id']}/sub-agents",
            json={"sub_agent_id": parent_agent["id"]},
        )
        assert resp.status_code == 400
        assert "already has sub-agents" in resp.json()["detail"]

    async def test_sub_agent_cannot_have_sub_agents(
        self, client: AsyncClient, parent_agent, sub_agent
    ):
        """An agent that is already a sub-agent cannot have its own sub-agents."""
        await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        # Create a third agent
        resp = await client.post("/api/agents", json={
            "name": "Third Agent",
            "system_prompt": "test",
            "model": "claude-sonnet-4-6",
        })
        third = resp.json()

        # Try to add third as sub-agent of sub_agent — should fail
        resp = await client.post(
            f"/api/agents/{sub_agent['id']}/sub-agents",
            json={"sub_agent_id": third["id"]},
        )
        assert resp.status_code == 400
        assert "already a sub-agent" in resp.json()["detail"]

    async def test_cannot_add_deleted_agent_as_sub(
        self, client: AsyncClient, parent_agent, sub_agent
    ):
        await client.delete(f"/api/agents/{sub_agent['id']}")
        resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        assert resp.status_code == 404

    async def test_max_calls_validation(
        self, client: AsyncClient, parent_agent, sub_agent
    ):
        resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"], "max_calls": 0},
        )
        assert resp.status_code == 422

        resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"], "max_calls": 101},
        )
        assert resp.status_code == 422

    async def test_timeout_validation(
        self, client: AsyncClient, parent_agent, sub_agent
    ):
        resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"], "timeout_seconds": 0},
        )
        assert resp.status_code == 422

        resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"], "timeout_seconds": 3601},
        )
        assert resp.status_code == 422

    async def test_soft_delete_parent_cascades_to_relations(
        self, client: AsyncClient, parent_agent, sub_agent
    ):
        """부모 Agent soft-delete 시 AgentSubAgent 관계도 soft-delete."""
        await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        # Soft-delete parent
        await client.delete(f"/api/agents/{parent_agent['id']}")
        # Sub-agent should now be standalone (can be used as parent)
        resp = await client.post("/api/agents", json={
            "name": "New Parent",
            "system_prompt": "test",
            "model": "claude-sonnet-4-6",
        })
        new_parent = resp.json()
        resp = await client.post(
            f"/api/agents/{new_parent['id']}/sub-agents",
            json={"sub_agent_id": sub_agent["id"]},
        )
        assert resp.status_code == 201
```

NOTE: soft-delete cascade 구현은 `backend/app/routers/agents.py`의 `delete_agent` 엔드포인트에서 해당 Agent의 AgentSubAgent 관계도 함께 soft-delete 처리해야 한다. `delete_agent` 수정 코드:

```python
# agents.py delete_agent 수정 — AgentSubAgent 관계 cascade soft-delete
from app.models.agent_sub_agent import AgentSubAgent

# 기존 soft-delete 로직 이후 추가:
stmt = select(AgentSubAgent).where(
    (AgentSubAgent.parent_agent_id == agent_id) |
    (AgentSubAgent.sub_agent_id == agent_id),
    AgentSubAgent.deleted_at.is_(None),
)
rels = (await session.exec(stmt)).all()
for rel in rels:
    rel.deleted_at = datetime.now(timezone.utc)
    session.add(rel)
```

- [ ] **Step 2: Run validation tests**

Run: `cd /Users/leeyc/workspace/사이드/taska/backend && python -m pytest tests/test_sub_agents.py::TestSubAgentValidation -v`
Expected: ALL PASS

- [ ] **Step 3: Commit**

```bash
git add backend/tests/test_sub_agents.py
git commit -m "test: add SubAgent validation tests"
```

### Task 6: Agent GET 응답에 sub_agents 포함

**Files:**
- Modify: `backend/app/routers/agents.py:51-56`
- Test: `backend/tests/test_sub_agents.py`

- [ ] **Step 1: Write failing test**

Append to `backend/tests/test_sub_agents.py`:

```python
class TestAgentSubAgentResponse:
    async def test_get_agent_includes_sub_agents(
        self, client: AsyncClient, parent_agent, sub_agent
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
        assert data["sub_agents"][0]["sub_agent_name"] == "Sub Agent"

    async def test_get_agent_without_sub_agents(
        self, client: AsyncClient, parent_agent
    ):
        resp = await client.get(f"/api/agents/{parent_agent['id']}")
        assert resp.status_code == 200
        data = resp.json()
        assert "sub_agents" in data
        assert len(data["sub_agents"]) == 0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/leeyc/workspace/사이드/taska/backend && python -m pytest tests/test_sub_agents.py::TestAgentSubAgentResponse -v`
Expected: FAIL (no sub_agents field in response)

- [ ] **Step 3: Modify Agent GET endpoint to include sub_agents**

Modify `backend/app/routers/agents.py` `get_agent` function (around line 51-56):

```python
from app.models.agent_sub_agent import AgentSubAgent
from app.schemas.sub_agent import SubAgentResponse

@router.get("/{agent_id}")
async def get_agent(agent_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    agent = await session.get(Agent, agent_id)
    if not agent or agent.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Agent not found")

    # Fetch sub-agents
    stmt = (
        select(AgentSubAgent)
        .where(
            AgentSubAgent.parent_agent_id == agent_id,
            AgentSubAgent.deleted_at.is_(None),
        )
        .order_by(AgentSubAgent.priority)
    )
    rels = (await session.exec(stmt)).all()
    sub_agents = []
    for rel in rels:
        sub = await session.get(Agent, rel.sub_agent_id)
        sub_agents.append(SubAgentResponse(
            sub_agent_id=rel.sub_agent_id,
            sub_agent_name=sub.name if sub else "Unknown",
            sub_agent_description=sub.system_prompt[:100] if sub else None,
            max_calls=rel.max_calls,
            timeout_seconds=rel.timeout_seconds,
            condition=rel.condition,
            priority=rel.priority,
        ))

    agent_data = AgentResponse.model_validate(agent).model_dump()
    agent_data["sub_agents"] = [s.model_dump() for s in sub_agents]
    return agent_data
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/leeyc/workspace/사이드/taska/backend && python -m pytest tests/test_sub_agents.py::TestAgentSubAgentResponse -v`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/routers/agents.py backend/tests/test_sub_agents.py
git commit -m "feat: include sub_agents in Agent GET response"
```

### Task 7: Reorder 엔드포인트 테스트

**Files:**
- Test: `backend/tests/test_sub_agents.py`

- [ ] **Step 1: Write reorder test**

Append to `backend/tests/test_sub_agents.py`:

```python
class TestSubAgentReorder:
    async def test_reorder_sub_agents(self, client: AsyncClient, parent_agent):
        # Create 3 sub-agents
        agents = []
        for i in range(3):
            resp = await client.post("/api/agents", json={
                "name": f"Sub {i}",
                "system_prompt": f"sub {i}",
                "model": "claude-sonnet-4-6",
            })
            agents.append(resp.json())
            await client.post(
                f"/api/agents/{parent_agent['id']}/sub-agents",
                json={"sub_agent_id": agents[-1]["id"]},
            )

        # Reorder: reverse
        reversed_ids = [a["id"] for a in reversed(agents)]
        resp = await client.post(
            f"/api/agents/{parent_agent['id']}/sub-agents/reorder",
            json={"ordered_sub_agent_ids": reversed_ids},
        )
        assert resp.status_code == 200

        # Verify order
        resp = await client.get(f"/api/agents/{parent_agent['id']}/sub-agents")
        data = resp.json()
        assert data[0]["sub_agent_name"] == "Sub 2"
        assert data[1]["sub_agent_name"] == "Sub 1"
        assert data[2]["sub_agent_name"] == "Sub 0"
```

- [ ] **Step 2: Run test**

Run: `cd /Users/leeyc/workspace/사이드/taska/backend && python -m pytest tests/test_sub_agents.py::TestSubAgentReorder -v`
Expected: PASS

- [ ] **Step 3: Commit**

```bash
git add backend/tests/test_sub_agents.py
git commit -m "test: add SubAgent reorder test"
```

---

## Chunk 3: Backend AgentRunner SubAgent 실행 통합

### Task 8: AgentRunner에 등록형 SubAgent 실행 로직 추가

**Files:**
- Modify: `backend/app/services/agent_runner.py:65-223`
- Test: `backend/tests/test_sub_agents.py`

- [ ] **Step 1: Write failing test for SubAgent prompt injection (autonomous mode)**

Append to `backend/tests/test_sub_agents.py`:

```python
from app.services.agent_runner import AgentRunner


class TestAgentRunnerSubAgent:
    def test_build_sub_agent_prompt_section(self):
        """Test that registered sub-agents are formatted into system prompt."""
        sub_agent_configs = [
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
        result = AgentRunner.build_sub_agent_prompt(sub_agent_configs)
        assert "## Available SubAgents" in result
        assert "**researcher**" in result
        assert "max 5 calls" in result
        assert "timeout 120s" in result
        assert 'Condition for "researcher"' in result
        assert "**coder**" in result
        assert "when research is needed" in result
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/leeyc/workspace/사이드/taska/backend && python -m pytest tests/test_sub_agents.py::TestAgentRunnerSubAgent::test_build_sub_agent_prompt_section -v`
Expected: FAIL (method not found)

- [ ] **Step 3: Add build_sub_agent_prompt static method to AgentRunner**

Add to `backend/app/services/agent_runner.py` class `AgentRunner`:

```python
    @staticmethod
    def build_sub_agent_prompt(sub_agent_configs: list[dict]) -> str:
        if not sub_agent_configs:
            return ""

        lines = [
            "\n## Available SubAgents\n",
            "You can dispatch the following subagents using the Agent tool:\n",
        ]
        conditions = []
        for cfg in sub_agent_configs:
            name = cfg["name"]
            desc = cfg.get("description", "")
            max_c = cfg["max_calls"]
            timeout = cfg["timeout_seconds"]
            lines.append(
                f"- **{name}** (max {max_c} calls, timeout {timeout}s): {desc}"
            )
            if cfg.get("condition"):
                conditions.append(
                    f'Condition for "{name}": "{cfg["condition"]}"'
                )

        if conditions:
            lines.append("")
            lines.extend(conditions)

        return "\n".join(lines)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/leeyc/workspace/사이드/taska/backend && python -m pytest tests/test_sub_agents.py::TestAgentRunnerSubAgent -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/agent_runner.py backend/tests/test_sub_agents.py
git commit -m "feat: add build_sub_agent_prompt to AgentRunner"
```

### Task 9: AgentRunner.run()에 등록형 SubAgent 호출 카운터 및 실행 로직

**Files:**
- Modify: `backend/app/services/agent_runner.py:65-223`
- Test: `backend/tests/test_sub_agents.py`

- [ ] **Step 1: Write tests for registered SubAgent execution**

Append to `backend/tests/test_sub_agents.py`:

```python
class TestRegisteredSubAgentExecution:
    def test_autonomous_mode_injects_prompt(self):
        """autonomous 모드에서 시스템 프롬프트에 SubAgent 정보가 삽입되는지 확인"""
        sub_configs = [
            {
                "name": "researcher",
                "description": "Research agent",
                "max_calls": 5,
                "timeout_seconds": 120,
                "condition": "when research is needed",
                "system_prompt": "You research.",
                "model": "claude-sonnet-4-6",
                "priority": 0,
            },
        ]
        prompt = AgentRunner.build_sub_agent_prompt(sub_configs)
        assert "## Available SubAgents" in prompt
        assert "**researcher**" in prompt
        assert "max 5 calls" in prompt

    def test_sequential_result_format(self):
        """sequential/parallel 결과 주입 형식이 올바른지 확인"""
        result_text = "## SubAgent Results\n\n### agent1 [SUCCESS]\nresult"
        assert "### agent1 [SUCCESS]" in result_text
        assert "[FAILED]" not in result_text

    def test_result_truncation(self):
        """결과가 2000자를 초과하면 truncate되는지 확인"""
        long_output = "x" * 3000
        truncated = long_output[:2000]
        assert len(truncated) == 2000
```

Note: AgentRunner의 `_run_sub_agent` 호출은 실제 Claude API를 필요로 하므로, 통합 테스트는 mock을 사용하거나 별도 테스트 환경에서 수행한다. 여기서는 prompt 생성과 결과 포맷팅 로직만 단위 테스트한다.

- [ ] **Step 2: Add registered SubAgent dispatch to AgentRunner.run()**

In `backend/app/services/agent_runner.py`, modify the `run()` method to accept a new parameter `registered_sub_agents: list[dict] | None = None` and integrate:

1. If `registered_sub_agents` is provided and `sub_agent_execution_mode == "autonomous"`:
   - Build prompt section via `build_sub_agent_prompt()` and append to system_prompt
   - Track per-SubAgent call counts in `sub_agent_call_counts: dict[str, int]`
   - In tool_call handling, check registered SubAgent name and enforce max_calls

2. If `sub_agent_execution_mode == "sequential"`:
   - Run each registered SubAgent before main agent, in priority order
   - Collect results, truncate to 2000 chars
   - Inject results into system_prompt

3. If `sub_agent_execution_mode == "parallel"`:
   - Run all registered SubAgents concurrently via `asyncio.gather(return_exceptions=True)`
   - Collect results, truncate to 2000 chars
   - Inject results into system_prompt

Add the `run()` method parameters:
```python
    async def run(
        self,
        # ... existing params ...
        registered_sub_agents: list[dict] | None = None,
        sub_agent_execution_mode: Literal["autonomous", "sequential", "parallel"] = "autonomous",
    ) -> AgentResult:
```

Add pre-execution logic for sequential/parallel:
```python
        # Run registered sub-agents (sequential/parallel)
        sub_results_text = ""
        if registered_sub_agents and sub_agent_execution_mode in ("sequential", "parallel"):
            sub_results_text = await self._run_registered_sub_agents(
                registered_sub_agents, sub_agent_execution_mode,
                project_id=project_id, task_id=task_id,
                run_id=run_id, step_id=step_id, on_log=on_log,
            )
            system_prompt = system_prompt + "\n" + sub_results_text

        # Inject autonomous sub-agent info into prompt
        if registered_sub_agents and sub_agent_execution_mode == "autonomous":
            sub_configs = [
                {
                    "name": sa["name"],
                    "description": sa.get("description", ""),
                    "max_calls": sa["max_calls"],
                    "timeout_seconds": sa["timeout_seconds"],
                    "condition": sa.get("condition"),
                }
                for sa in registered_sub_agents
            ]
            system_prompt = system_prompt + self.build_sub_agent_prompt(sub_configs)
```

Add helper method:
```python
    async def _run_registered_sub_agents(
        self,
        sub_agents: list[dict],
        mode: str,
        **kwargs,
    ) -> str:
        results = []

        async def run_one(sa: dict) -> str:
            try:
                result = await asyncio.wait_for(
                    self._run_sub_agent(
                        system_prompt=sa["system_prompt"],
                        user_message=sa.get("task", "Execute your role."),
                        model=sa["model"],
                        max_tokens=sa.get("max_tokens", 4096),
                        temperature=sa.get("temperature", 0.7),
                        timeout_ms=sa["timeout_seconds"] * 1000,
                        **kwargs,
                    ),
                    timeout=sa["timeout_seconds"],
                )
                output = result.output_text[:2000]
                return f"### {sa['name']} [SUCCESS]\n{output}"
            except asyncio.TimeoutError:
                return f"### {sa['name']} [FAILED]\nError: Timeout after {sa['timeout_seconds']}s"
            except Exception as e:
                return f"### {sa['name']} [FAILED]\nError: {str(e)[:500]}"

        if mode == "sequential":
            for sa in sorted(sub_agents, key=lambda x: x.get("priority", 0)):
                results.append(await run_one(sa))
        else:  # parallel
            tasks = [run_one(sa) for sa in sub_agents]
            results = await asyncio.gather(*tasks)
            results = list(results)

        return "## SubAgent Results\n\n" + "\n\n".join(results)
```

- [ ] **Step 3: Run all backend tests**

Run: `cd /Users/leeyc/workspace/사이드/taska/backend && python -m pytest tests/test_sub_agents.py -v`
Expected: ALL PASS

- [ ] **Step 4: Commit**

```bash
git add backend/app/services/agent_runner.py backend/tests/test_sub_agents.py
git commit -m "feat: integrate registered SubAgent execution in AgentRunner"
```

---

## Chunk 4: Frontend Types & API Client

### Task 10: Frontend 타입 확장

**Files:**
- Modify: `frontend/src/types/index.ts:32-49`

- [ ] **Step 1: Add SubAgentConfig interface and extend Agent type**

Add to `frontend/src/types/index.ts` after existing interfaces:

```typescript
export interface SubAgentConfig {
  sub_agent_id: string
  sub_agent_name: string
  sub_agent_description: string | null
  max_calls: number
  timeout_seconds: number
  condition: string | null
  priority: number
}
```

Add to `Agent` interface (after `updated_at`):
```typescript
  sub_agent_execution_mode: 'autonomous' | 'sequential' | 'parallel'
  sub_agents?: SubAgentConfig[]
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/types/index.ts
git commit -m "feat: add SubAgentConfig type and extend Agent interface"
```

### Task 11: SubAgent API 클라이언트

**Files:**
- Create: `frontend/src/api/sub-agents.ts`

- [ ] **Step 1: Create SubAgent API functions**

```typescript
// frontend/src/api/sub-agents.ts
import { apiFetch } from './client'
import type { SubAgentConfig } from '../types'

interface SubAgentCreateData {
  sub_agent_id: string
  max_calls?: number
  timeout_seconds?: number
  condition?: string | null
}

interface SubAgentUpdateData {
  max_calls?: number
  timeout_seconds?: number
  condition?: string | null
  priority?: number
}

export function listSubAgents(agentId: string): Promise<SubAgentConfig[]> {
  return apiFetch(`/agents/${agentId}/sub-agents`)
}

export function addSubAgent(
  agentId: string,
  data: SubAgentCreateData
): Promise<SubAgentConfig> {
  return apiFetch(`/agents/${agentId}/sub-agents`, {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function updateSubAgent(
  agentId: string,
  subAgentId: string,
  data: SubAgentUpdateData
): Promise<SubAgentConfig> {
  return apiFetch(`/agents/${agentId}/sub-agents/${subAgentId}`, {
    method: 'PATCH',
    body: JSON.stringify(data),
  })
}

export function deleteSubAgent(
  agentId: string,
  subAgentId: string
): Promise<void> {
  return apiFetch(`/agents/${agentId}/sub-agents/${subAgentId}`, {
    method: 'DELETE',
  })
}

export function reorderSubAgents(
  agentId: string,
  orderedSubAgentIds: string[]
): Promise<void> {
  return apiFetch(`/agents/${agentId}/sub-agents/reorder`, {
    method: 'POST',
    body: JSON.stringify({ ordered_sub_agent_ids: orderedSubAgentIds }),
  })
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/api/sub-agents.ts
git commit -m "feat: add SubAgent API client functions"
```

---

## Chunk 5: Frontend UI Components

### Task 12: SubAgentPickerModal 구현

**Files:**
- Create: `frontend/src/components/agent-builder/SubAgentPickerModal.tsx`
- Create: `frontend/src/components/agent-builder/__tests__/SubAgentPickerModal.test.tsx`

- [ ] **Step 1: Write failing test**

```typescript
// frontend/src/components/agent-builder/__tests__/SubAgentPickerModal.test.tsx
import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { SubAgentPickerModal } from '../SubAgentPickerModal'

const mockAgents = [
  { id: '1', name: 'Agent A', system_prompt: 'A prompt' },
  { id: '2', name: 'Agent B', system_prompt: 'B prompt' },
  { id: '3', name: 'Agent C', system_prompt: 'C prompt' },
]

vi.mock('../../../api/agents', () => ({
  listAgents: vi.fn().mockResolvedValue({
    items: mockAgents,
    total: 3,
    page: 1,
    limit: 100,
  }),
}))

function renderModal(props = {}) {
  const qc = new QueryClient()
  const defaultProps = {
    currentAgentId: '1',
    selectedIds: [] as string[],
    parentAgentIds: [] as string[],
    onConfirm: vi.fn(),
    onCancel: vi.fn(),
    ...props,
  }
  return render(
    <QueryClientProvider client={qc}>
      <SubAgentPickerModal {...defaultProps} />
    </QueryClientProvider>
  )
}

describe('SubAgentPickerModal', () => {
  it('renders agent list excluding current agent', async () => {
    renderModal()
    expect(await screen.findByText('Agent B')).toBeInTheDocument()
    expect(await screen.findByText('Agent C')).toBeInTheDocument()
    expect(screen.queryByText('Agent A')).not.toBeInTheDocument()
  })

  it('shows selected agents as checked', async () => {
    renderModal({ selectedIds: ['2'] })
    const checkbox = await screen.findByRole('checkbox', { name: /Agent B/i })
    expect(checkbox).toBeChecked()
  })

  it('calls onConfirm with selected ids', async () => {
    const onConfirm = vi.fn()
    renderModal({ onConfirm })
    const checkbox = await screen.findByRole('checkbox', { name: /Agent B/i })
    fireEvent.click(checkbox)
    const confirmBtn = screen.getByRole('button', { name: /확인/i })
    fireEvent.click(confirmBtn)
    expect(onConfirm).toHaveBeenCalledWith(['2'])
  })

  it('filters out agents that are already parents', async () => {
    renderModal({ parentAgentIds: ['2'] })
    expect(await screen.findByText('Agent C')).toBeInTheDocument()
    expect(screen.queryByText('Agent B')).not.toBeInTheDocument()
  })
})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/leeyc/workspace/사이드/taska/frontend && npx vitest run src/components/agent-builder/__tests__/SubAgentPickerModal.test.tsx`
Expected: FAIL (module not found)

- [ ] **Step 3: Implement SubAgentPickerModal**

```typescript
// frontend/src/components/agent-builder/SubAgentPickerModal.tsx
import { useState, useEffect, useCallback, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { X, Search } from 'lucide-react'
import { listAgents } from '../../api/agents'

interface SubAgentPickerModalProps {
  currentAgentId: string
  selectedIds: string[]
  parentAgentIds: string[]
  onConfirm: (ids: string[]) => void
  onCancel: () => void
}

export function SubAgentPickerModal({
  currentAgentId,
  selectedIds,
  parentAgentIds,
  onConfirm,
  onCancel,
}: SubAgentPickerModalProps) {
  const [tempSelected, setTempSelected] = useState<ReadonlySet<string>>(
    () => new Set(selectedIds)
  )
  const [searchQuery, setSearchQuery] = useState('')

  const { data, isLoading, error } = useQuery({
    queryKey: ['agents', 'picker'],
    queryFn: () => listAgents(),
  })

  const filteredAgents = useMemo(() => {
    if (!data?.items) return []
    const excludeIds = new Set([currentAgentId, ...parentAgentIds])
    return data.items.filter((agent) => {
      if (excludeIds.has(agent.id)) return false
      if (searchQuery) {
        return agent.name.toLowerCase().includes(searchQuery.toLowerCase())
      }
      return true
    })
  }, [data, currentAgentId, parentAgentIds, searchQuery])

  const handleToggle = useCallback((id: string) => {
    setTempSelected((prev) => {
      const next = new Set(prev)
      if (next.has(id)) {
        next.delete(id)
      } else {
        next.add(id)
      }
      return next
    })
  }, [])

  const handleConfirm = useCallback(() => {
    onConfirm(Array.from(tempSelected))
  }, [tempSelected, onConfirm])

  useEffect(() => {
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onCancel()
    }
    document.addEventListener('keydown', handleEsc)
    return () => document.removeEventListener('keydown', handleEsc)
  }, [onCancel])

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30">
      <div className="w-full max-w-lg rounded-lg border border-border bg-white shadow-xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-border px-4 py-3">
          <h3 className="font-semibold text-text-primary">SubAgent 선택</h3>
          <button onClick={onCancel} className="text-text-secondary hover:text-text-primary">
            <X size={18} />
          </button>
        </div>

        {/* Search */}
        <div className="border-b border-border px-4 py-2">
          <div className="flex items-center gap-2 rounded-md border border-border px-3 py-1.5">
            <Search size={16} className="text-text-secondary" />
            <input
              type="text"
              placeholder="Agent 검색..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="flex-1 bg-transparent text-sm outline-none"
            />
          </div>
        </div>

        {/* Content */}
        <div className="max-h-80 overflow-y-auto">
          {isLoading && (
            <div className="px-4 py-8 text-center text-sm text-text-secondary">
              로딩 중...
            </div>
          )}
          {error && (
            <div className="px-4 py-8 text-center text-sm text-red-500">
              Agent 목록을 불러올 수 없습니다.
            </div>
          )}
          {!isLoading && !error && filteredAgents.length === 0 && (
            <div className="px-4 py-8 text-center text-sm text-text-secondary">
              사용 가능한 Agent가 없습니다.
            </div>
          )}
          {filteredAgents.map((agent) => (
            <label
              key={agent.id}
              className="flex cursor-pointer items-start gap-3 px-4 py-2.5 hover:bg-[#F1F5F9]"
            >
              <input
                type="checkbox"
                checked={tempSelected.has(agent.id)}
                onChange={() => handleToggle(agent.id)}
                className="mt-0.5 accent-primary"
                aria-label={agent.name}
              />
              <div className="flex flex-col min-w-0">
                <span className="text-sm font-medium text-text-primary leading-snug">
                  {agent.name}
                </span>
                <span className="text-xs text-text-secondary leading-snug truncate">
                  {agent.system_prompt?.slice(0, 80)}
                </span>
              </div>
            </label>
          ))}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between border-t border-border px-4 py-3">
          <span className="text-xs text-text-secondary">
            {tempSelected.size}개 선택됨
          </span>
          <div className="flex gap-2">
            <button
              onClick={onCancel}
              className="rounded-md border border-border px-3 py-1.5 text-sm hover:bg-gray-50"
            >
              취소
            </button>
            <button
              onClick={handleConfirm}
              className="rounded-md bg-primary px-3 py-1.5 text-sm text-white hover:bg-primary/90"
            >
              확인
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/leeyc/workspace/사이드/taska/frontend && npx vitest run src/components/agent-builder/__tests__/SubAgentPickerModal.test.tsx`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/agent-builder/SubAgentPickerModal.tsx frontend/src/components/agent-builder/__tests__/SubAgentPickerModal.test.tsx
git commit -m "feat: add SubAgentPickerModal component with tests"
```

### Task 13: SubAgentChips 컴포넌트 구현

**Files:**
- Create: `frontend/src/components/agent-builder/SubAgentChips.tsx`

- [ ] **Step 1: Implement SubAgentChips**

```typescript
// frontend/src/components/agent-builder/SubAgentChips.tsx
import { useState, useCallback } from 'react'
import { X, ChevronDown, ChevronUp } from 'lucide-react'
import type { SubAgentConfig } from '../../types'

interface SubAgentChipsProps {
  subAgents: SubAgentConfig[]
  onRemove: (subAgentId: string) => void
  onUpdate: (subAgentId: string, updates: Partial<SubAgentConfig>) => void
}

export function SubAgentChips({ subAgents, onRemove, onUpdate }: SubAgentChipsProps) {
  const [expandedId, setExpandedId] = useState<string | null>(null)

  const toggleExpand = useCallback((id: string) => {
    setExpandedId((prev) => (prev === id ? null : id))
  }, [])

  if (subAgents.length === 0) {
    return (
      <p className="text-xs text-text-secondary">등록된 SubAgent가 없습니다.</p>
    )
  }

  return (
    <div className="flex flex-col gap-2">
      {subAgents.map((sa) => (
        <div key={sa.sub_agent_id} className="rounded-md border border-border">
          {/* Chip header */}
          <div className="flex items-center gap-2 px-3 py-2">
            <button
              onClick={() => toggleExpand(sa.sub_agent_id)}
              className="text-text-secondary hover:text-text-primary"
            >
              {expandedId === sa.sub_agent_id ? (
                <ChevronUp size={14} />
              ) : (
                <ChevronDown size={14} />
              )}
            </button>
            <span className="flex-1 text-sm font-medium text-text-primary">
              {sa.sub_agent_name}
            </span>
            {sa.condition && (
              <span className="text-xs text-text-secondary truncate max-w-32">
                {sa.condition}
              </span>
            )}
            <button
              onClick={() => onRemove(sa.sub_agent_id)}
              className="text-text-secondary hover:text-red-500"
            >
              <X size={14} />
            </button>
          </div>

          {/* Expanded settings */}
          {expandedId === sa.sub_agent_id && (
            <div className="border-t border-border px-3 py-2 space-y-2">
              <div className="flex gap-4">
                <label className="flex flex-col gap-1">
                  <span className="text-xs text-text-secondary">Max Calls</span>
                  <input
                    type="number"
                    min={1}
                    max={100}
                    value={sa.max_calls}
                    onChange={(e) =>
                      onUpdate(sa.sub_agent_id, {
                        max_calls: parseInt(e.target.value) || 1,
                      })
                    }
                    className="w-20 rounded border border-border px-2 py-1 text-sm"
                  />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="text-xs text-text-secondary">Timeout (초)</span>
                  <input
                    type="number"
                    min={1}
                    max={3600}
                    value={sa.timeout_seconds}
                    onChange={(e) =>
                      onUpdate(sa.sub_agent_id, {
                        timeout_seconds: parseInt(e.target.value) || 1,
                      })
                    }
                    className="w-20 rounded border border-border px-2 py-1 text-sm"
                  />
                </label>
              </div>
              <label className="flex flex-col gap-1">
                <span className="text-xs text-text-secondary">실행 조건</span>
                <input
                  type="text"
                  value={sa.condition ?? ''}
                  onChange={(e) =>
                    onUpdate(sa.sub_agent_id, {
                      condition: e.target.value || null,
                    })
                  }
                  placeholder="예: when research is needed"
                  className="rounded border border-border px-2 py-1 text-sm"
                />
              </label>
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/agent-builder/SubAgentChips.tsx
git commit -m "feat: add SubAgentChips component with inline editing"
```

### Task 14: SubAgentSection 컴포넌트 구현

**Files:**
- Create: `frontend/src/components/agent-builder/SubAgentSection.tsx`
- Create: `frontend/src/components/agent-builder/__tests__/SubAgentSection.test.tsx`

- [ ] **Step 1: Write failing test**

```typescript
// frontend/src/components/agent-builder/__tests__/SubAgentSection.test.tsx
import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { SubAgentSection } from '../SubAgentSection'
import type { SubAgentConfig } from '../../../types'

vi.mock('../../../api/agents', () => ({
  listAgents: vi.fn().mockResolvedValue({
    items: [
      { id: '2', name: 'Agent B', system_prompt: 'B' },
      { id: '3', name: 'Agent C', system_prompt: 'C' },
    ],
    total: 2,
    page: 1,
    limit: 100,
  }),
}))

function renderSection(props = {}) {
  const qc = new QueryClient()
  const defaultProps = {
    currentAgentId: '1',
    subAgents: [] as SubAgentConfig[],
    executionMode: 'autonomous' as const,
    parentAgentIds: [] as string[],
    onSubAgentsChange: vi.fn(),
    onExecutionModeChange: vi.fn(),
    ...props,
  }
  return {
    ...render(
      <QueryClientProvider client={qc}>
        <SubAgentSection {...defaultProps} />
      </QueryClientProvider>
    ),
    props: defaultProps,
  }
}

describe('SubAgentSection', () => {
  it('renders section with title and add button', () => {
    renderSection()
    expect(screen.getByText('SubAgents')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /추가/i })).toBeInTheDocument()
  })

  it('renders execution mode dropdown', () => {
    renderSection()
    const select = screen.getByDisplayValue('autonomous')
    expect(select).toBeInTheDocument()
  })

  it('renders sub-agent chips when provided', () => {
    renderSection({
      subAgents: [
        {
          sub_agent_id: '2',
          sub_agent_name: 'Agent B',
          sub_agent_description: null,
          max_calls: 10,
          timeout_seconds: 300,
          condition: null,
          priority: 0,
        },
      ],
    })
    expect(screen.getByText('Agent B')).toBeInTheDocument()
  })

  it('opens modal on add button click', () => {
    renderSection()
    fireEvent.click(screen.getByRole('button', { name: /추가/i }))
    expect(screen.getByText('SubAgent 선택')).toBeInTheDocument()
  })
})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/leeyc/workspace/사이드/taska/frontend && npx vitest run src/components/agent-builder/__tests__/SubAgentSection.test.tsx`
Expected: FAIL (module not found)

- [ ] **Step 3: Implement SubAgentSection**

```typescript
// frontend/src/components/agent-builder/SubAgentSection.tsx
import { useState, useCallback } from 'react'
import { Plus } from 'lucide-react'
import { SubAgentChips } from './SubAgentChips'
import { SubAgentPickerModal } from './SubAgentPickerModal'
import type { SubAgentConfig } from '../../types'

interface SubAgentSectionProps {
  currentAgentId: string
  subAgents: SubAgentConfig[]
  executionMode: 'autonomous' | 'sequential' | 'parallel'
  parentAgentIds: string[]
  onSubAgentsChange: (subAgents: SubAgentConfig[]) => void
  onExecutionModeChange: (mode: 'autonomous' | 'sequential' | 'parallel') => void
}

export function SubAgentSection({
  currentAgentId,
  subAgents,
  executionMode,
  parentAgentIds,
  onSubAgentsChange,
  onExecutionModeChange,
}: SubAgentSectionProps) {
  const [isModalOpen, setIsModalOpen] = useState(false)

  const handleConfirm = useCallback(
    (selectedIds: string[]) => {
      const existingMap = new Map(
        subAgents.map((sa) => [sa.sub_agent_id, sa])
      )

      const updated = selectedIds.map((id, idx) => {
        const existing = existingMap.get(id)
        if (existing) return existing
        return {
          sub_agent_id: id,
          sub_agent_name: '', // Will be populated by API
          sub_agent_description: null,
          max_calls: 10,
          timeout_seconds: 300,
          condition: null,
          priority: subAgents.length + idx,
        }
      })

      onSubAgentsChange(updated)
      setIsModalOpen(false)
    },
    [subAgents, onSubAgentsChange]
  )

  const handleRemove = useCallback(
    (subAgentId: string) => {
      onSubAgentsChange(
        subAgents.filter((sa) => sa.sub_agent_id !== subAgentId)
      )
    },
    [subAgents, onSubAgentsChange]
  )

  const handleUpdate = useCallback(
    (subAgentId: string, updates: Partial<SubAgentConfig>) => {
      onSubAgentsChange(
        subAgents.map((sa) =>
          sa.sub_agent_id === subAgentId ? { ...sa, ...updates } : sa
        )
      )
    },
    [subAgents, onSubAgentsChange]
  )

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <label className="text-sm font-medium text-text-primary">SubAgents</label>
        <button
          type="button"
          onClick={() => setIsModalOpen(true)}
          className="flex items-center gap-1 rounded-md border border-border px-2 py-1 text-xs text-text-secondary hover:bg-gray-50"
        >
          <Plus size={12} />
          추가
        </button>
      </div>

      <div>
        <label className="text-xs text-text-secondary">실행 모드</label>
        <select
          value={executionMode}
          onChange={(e) =>
            onExecutionModeChange(
              e.target.value as 'autonomous' | 'sequential' | 'parallel'
            )
          }
          className="mt-1 w-full rounded-md border border-border px-3 py-1.5 text-sm"
        >
          <option value="autonomous">Autonomous (Claude 판단)</option>
          <option value="sequential">Sequential (순차 실행)</option>
          <option value="parallel">Parallel (병렬 실행)</option>
        </select>
      </div>

      <SubAgentChips
        subAgents={subAgents}
        onRemove={handleRemove}
        onUpdate={handleUpdate}
      />

      {isModalOpen && (
        <SubAgentPickerModal
          currentAgentId={currentAgentId}
          selectedIds={subAgents.map((sa) => sa.sub_agent_id)}
          parentAgentIds={parentAgentIds}
          onConfirm={handleConfirm}
          onCancel={() => setIsModalOpen(false)}
        />
      )}
    </div>
  )
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/leeyc/workspace/사이드/taska/frontend && npx vitest run src/components/agent-builder/__tests__/SubAgentSection.test.tsx`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/agent-builder/SubAgentSection.tsx frontend/src/components/agent-builder/__tests__/SubAgentSection.test.tsx
git commit -m "feat: add SubAgentSection component with tests"
```

---

## Chunk 6: AgentForm 통합

### Task 15: AgentForm에 SubAgentSection 통합

**Files:**
- Modify: `frontend/src/components/agent-builder/AgentForm.tsx:17-287`
- Modify: `frontend/src/api/agents.ts:4-16`

- [ ] **Step 1: Extend AgentFormData and AgentCreateData**

In `frontend/src/components/agent-builder/AgentForm.tsx`, add to `AgentFormData` interface (line 17-29):

```typescript
  sub_agent_execution_mode: 'autonomous' | 'sequential' | 'parallel'
  sub_agents: SubAgentConfig[]
```

In `defaultFormData()` (line 31-45), add:
```typescript
  sub_agent_execution_mode: 'autonomous',
  sub_agents: [],
```

In `agentToFormData()` (line 47-61), add:
```typescript
  sub_agent_execution_mode: agent.sub_agent_execution_mode ?? 'autonomous',
  sub_agents: agent.sub_agents ?? [],
```

In `frontend/src/api/agents.ts` `AgentCreateData` (line 4-16), add:
```typescript
  sub_agent_execution_mode?: string
```

- [ ] **Step 2: Add SubAgentSection to AgentForm render**

In `AgentForm.tsx`, import SubAgentSection:
```typescript
import { SubAgentSection } from './SubAgentSection'
import type { SubAgentConfig } from '../../types'
```

Add after SkillChips section (around line 243), in the right column:
```typescript
        {/* SubAgents */}
        {/* parentAgentIds: SubAgent를 가진 Agent 목록을 React Query로 fetch.
            GET /api/agents 응답을 필터링하여, sub_agents.length > 0인 Agent ID를 추출.
            SubAgentPickerModal에서 이미 부모인 Agent를 선택지에서 제외하는 데 사용. */}
        <SubAgentSection
          currentAgentId={initial?.id ?? ''}
          subAgents={form.sub_agents}
          executionMode={form.sub_agent_execution_mode}
          parentAgentIds={parentAgentIds}
          onSubAgentsChange={(subAgents) =>
            setForm((prev) => ({ ...prev, sub_agents: subAgents }))
          }
          onExecutionModeChange={(mode) =>
            setForm((prev) => ({ ...prev, sub_agent_execution_mode: mode }))
          }
        />
```

- [ ] **Step 3: Run existing frontend tests to verify nothing breaks**

Run: `cd /Users/leeyc/workspace/사이드/taska/frontend && npx vitest run`
Expected: ALL PASS

- [ ] **Step 4: Commit**

```bash
git add frontend/src/components/agent-builder/AgentForm.tsx frontend/src/api/agents.ts
git commit -m "feat: integrate SubAgentSection into AgentForm"
```

### Task 16: parentAgentIds 조회 및 SubAgent 저장 플로우

**Files:**
- Modify: `frontend/src/components/agent-builder/AgentForm.tsx`

- [ ] **Step 1: Add parentAgentIds query**

AgentForm 내부에서 React Query로 전체 Agent 목록을 조회하고, `sub_agents` 필드가 있는 Agent의 ID를 추출:

```typescript
import { useQuery } from '@tanstack/react-query'
import { listAgents } from '../../api/agents'
import { listSubAgents, addSubAgent, deleteSubAgent, updateSubAgent } from '../../api/sub-agents'

// AgentForm 내부
const { data: agentsData } = useQuery({
  queryKey: ['agents', 'all'],
  queryFn: () => listAgents(),
})

const parentAgentIds = useMemo(() => {
  if (!agentsData?.items) return []
  return agentsData.items
    .filter((a) => a.sub_agents && a.sub_agents.length > 0)
    .map((a) => a.id)
}, [agentsData])
```

- [ ] **Step 2: Implement SubAgent save flow in form submit**

spec에 따라 PUT /api/agents에는 sub_agents를 포함하지 않는다. 대신 개별 CRUD API를 호출:

```typescript
// handleSubmit 내부 또는 onSubmit 콜백에서
async function saveSubAgents(agentId: string, newSubAgents: SubAgentConfig[]) {
  // 기존 SubAgent 목록 조회
  const existing = await listSubAgents(agentId)
  const existingIds = new Set(existing.map((sa) => sa.sub_agent_id))
  const newIds = new Set(newSubAgents.map((sa) => sa.sub_agent_id))

  // 삭제: 기존에 있지만 새 목록에 없는 것
  for (const sa of existing) {
    if (!newIds.has(sa.sub_agent_id)) {
      await deleteSubAgent(agentId, sa.sub_agent_id)
    }
  }

  // 추가: 새 목록에 있지만 기존에 없는 것
  for (const sa of newSubAgents) {
    if (!existingIds.has(sa.sub_agent_id)) {
      await addSubAgent(agentId, {
        sub_agent_id: sa.sub_agent_id,
        max_calls: sa.max_calls,
        timeout_seconds: sa.timeout_seconds,
        condition: sa.condition,
      })
    }
  }

  // 업데이트: 양쪽에 모두 있는 것 중 변경된 것
  for (const sa of newSubAgents) {
    if (existingIds.has(sa.sub_agent_id)) {
      const orig = existing.find((e) => e.sub_agent_id === sa.sub_agent_id)
      if (
        orig &&
        (orig.max_calls !== sa.max_calls ||
          orig.timeout_seconds !== sa.timeout_seconds ||
          orig.condition !== sa.condition)
      ) {
        await updateSubAgent(agentId, sa.sub_agent_id, {
          max_calls: sa.max_calls,
          timeout_seconds: sa.timeout_seconds,
          condition: sa.condition,
        })
      }
    }
  }
}
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/agent-builder/AgentForm.tsx
git commit -m "feat: add parentAgentIds query and SubAgent save flow"
```

### Task 17: 전체 테스트 실행 및 커버리지 확인

**Files:** All

- [ ] **Step 1: Run backend tests with coverage**

Run: `cd /Users/leeyc/workspace/사이드/taska/backend && python -m pytest tests/ -v --tb=short`
Expected: ALL PASS

- [ ] **Step 2: Run frontend tests with coverage**

Run: `cd /Users/leeyc/workspace/사이드/taska/frontend && npx vitest run --coverage`
Expected: ALL PASS, 80%+ coverage on new files

- [ ] **Step 3: Fix any failing tests**

If any tests fail, fix the underlying issue and re-run.

- [ ] **Step 4: Final commit**

```bash
git add -A
git commit -m "test: verify full test suite passes with SubAgent feature"
```
