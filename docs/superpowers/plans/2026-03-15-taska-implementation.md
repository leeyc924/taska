# Taska Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a web dashboard for orchestrating AI agent workflows with real-time monitoring

**Architecture:** React SPA (TanStack Router) frontend + Python FastAPI backend with SQLite. Agents run as isolated asyncio tasks calling Claude SDK (OAuth). WebSocket for real-time streaming. Langfuse for observability.

**Tech Stack:** React 19, TanStack Router/Query, Tailwind CSS v4, dnd-kit, Vite, TypeScript | Python 3.12+, FastAPI, SQLModel, Anthropic SDK, Langfuse SDK, uv

**Spec:** `docs/superpowers/specs/2026-03-15-taska-orchestration-dashboard-design.md`

---

## File Map

### Backend

| File | Responsibility |
|------|---------------|
| `backend/pyproject.toml` | Python dependencies and project config |
| `backend/app/main.py` | FastAPI app entry, CORS, router mounts |
| `backend/app/config.py` | Settings (DB path, artifact path, OAuth) |
| `backend/app/database.py` | SQLite engine, session factory, init_db |
| `backend/app/models/__init__.py` | Re-export all models |
| `backend/app/models/project.py` | Project SQLModel |
| `backend/app/models/task.py` | Task SQLModel with status enum |
| `backend/app/models/agent.py` | Agent SQLModel |
| `backend/app/models/workflow.py` | Workflow + Step SQLModels |
| `backend/app/models/execution.py` | WorkflowRun + StepExecution SQLModels |
| `backend/app/schemas/common.py` | Pagination, sort query params |
| `backend/app/schemas/project.py` | Project create/update/response schemas |
| `backend/app/schemas/task.py` | Task schemas |
| `backend/app/schemas/agent.py` | Agent schemas |
| `backend/app/schemas/workflow.py` | Workflow + Step schemas |
| `backend/app/schemas/execution.py` | WorkflowRun + StepExecution schemas |
| `backend/app/routers/projects.py` | Project CRUD endpoints |
| `backend/app/routers/tasks.py` | Task CRUD endpoints |
| `backend/app/routers/agents.py` | Agent CRUD endpoints |
| `backend/app/routers/workflows.py` | Workflow CRUD + run/control endpoints |
| `backend/app/routers/workflow_runs.py` | WorkflowRun control + list endpoints |
| `backend/app/routers/ws.py` | WebSocket endpoint |
| `backend/app/services/workflow_engine.py` | Pipeline execution orchestration |
| `backend/app/services/agent_runner.py` | Agent process management |
| `backend/app/services/context_manager.py` | Shared context read/write |
| `backend/app/services/langfuse_client.py` | Langfuse tracing wrapper |
| `backend/app/routers/settings.py` | Settings CRUD endpoints |
| `backend/app/routers/stats.py` | Aggregation endpoints (tokens today) |
| `backend/app/utils/claude_client.py` | Anthropic SDK wrapper (OAuth) |
| `backend/app/utils/file_store.py` | Artifact file management |
| `backend/tests/conftest.py` | Test fixtures (test DB, test client) |
| `backend/tests/test_projects.py` | Project API tests |
| `backend/tests/test_tasks.py` | Task API tests |
| `backend/tests/test_agents.py` | Agent API tests |
| `backend/tests/test_workflows.py` | Workflow API tests |
| `backend/tests/test_workflow_engine.py` | Workflow engine unit tests |

### Frontend

| File | Responsibility |
|------|---------------|
| `frontend/package.json` | Node dependencies |
| `frontend/vite.config.ts` | Vite config with proxy |
| `frontend/tailwind.config.ts` | Tailwind v4 config |
| `frontend/tsconfig.json` | TypeScript config |
| `frontend/index.html` | HTML entry |
| `frontend/src/main.tsx` | React entry, router/query providers |
| `frontend/src/types/index.ts` | Shared TypeScript types |
| `frontend/src/api/client.ts` | Fetch wrapper with base URL |
| `frontend/src/api/projects.ts` | Project API calls |
| `frontend/src/api/tasks.ts` | Task API calls |
| `frontend/src/api/agents.ts` | Agent API calls |
| `frontend/src/api/workflows.ts` | Workflow + run API calls |
| `frontend/src/hooks/useWebSocket.ts` | WebSocket connection hook |
| `frontend/src/hooks/useAgentStream.ts` | Agent log stream hook |
| `frontend/src/components/ui/Badge.tsx` | Status badge component |
| `frontend/src/components/ui/Button.tsx` | Button variants |
| `frontend/src/components/ui/Card.tsx` | Card container |
| `frontend/src/components/ui/ProgressBar.tsx` | Progress bar |
| `frontend/src/components/layout/Sidebar.tsx` | Navigation sidebar |
| `frontend/src/components/kanban/KanbanBoard.tsx` | Kanban board with dnd-kit |
| `frontend/src/components/kanban/KanbanColumn.tsx` | Single kanban column |
| `frontend/src/components/kanban/KanbanCard.tsx` | Draggable task card |
| `frontend/src/components/pipeline/PipelineView.tsx` | Horizontal pipeline |
| `frontend/src/components/pipeline/StepCard.tsx` | Single step card |
| `frontend/src/components/pipeline/SubAgentTree.tsx` | Sub-agent tree |
| `frontend/src/components/agent-builder/AgentForm.tsx` | Agent create/edit form |
| `frontend/src/components/agent-builder/McpServerList.tsx` | MCP server manager |
| `frontend/src/components/agent-builder/TagList.tsx` | Skills/Tools tag input |
| `frontend/src/components/monitoring/LogStream.tsx` | Real-time log terminal |
| `frontend/src/components/monitoring/ControlButtons.tsx` | Pause/Stop/Inject buttons |
| `frontend/src/routes/__root.tsx` | Root layout with sidebar |
| `frontend/src/routes/index.tsx` | Dashboard page |
| `frontend/src/routes/projects/index.tsx` | Projects list page |
| `frontend/src/routes/projects/$projectId.tsx` | Kanban board page |
| `frontend/src/routes/tasks/$taskId.tsx` | Task detail + pipeline page |
| `frontend/src/routes/agents/index.tsx` | Agents list page |
| `frontend/src/routes/agents/new.tsx` | New agent page |
| `frontend/src/routes/agents/$agentId.tsx` | Edit agent page |
| `frontend/src/routes/runs.tsx` | Runs history page |
| `frontend/src/routes/settings.tsx` | Settings page |

---

## Chunk 1: Backend Foundation

### Task 1: Backend Project Setup

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/config.py`
- Create: `backend/app/database.py`

- [ ] **Step 1: Initialize Python project with uv**

```bash
cd /Users/leeyc/workspace/사이드/taska
mkdir -p backend/app
cd backend
uv init --name taska-backend
```

- [ ] **Step 2: Add dependencies to pyproject.toml**

```toml
[project]
name = "taska-backend"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.30.0",
    "sqlmodel>=0.0.22",
    "aiosqlite>=0.20.0",
    "anthropic>=0.40.0",
    "langfuse>=2.50.0",
    "pydantic-settings>=2.0.0",
    "python-dotenv>=1.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.24.0",
    "httpx>=0.27.0",
]
```

```bash
uv sync --all-extras
```

- [ ] **Step 3: Create config.py**

```python
# backend/app/config.py
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./taska.db"
    artifact_base_path: Path = Path("./artifacts")
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "http://localhost:3000"
    anthropic_api_key: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
```

- [ ] **Step 4: Create database.py**

```python
# backend/app/database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel

from app.config import settings

engine = create_async_engine(settings.database_url, echo=False)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)


async def get_session():
    async with async_session() as session:
        yield session
```

- [ ] **Step 5: Create main.py**

```python
# backend/app/main.py
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.artifact_base_path.mkdir(parents=True, exist_ok=True)
    await init_db()
    yield


app = FastAPI(title="Taska", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health():
    return {"status": "ok"}
```

- [ ] **Step 6: Verify server starts**

```bash
cd /Users/leeyc/workspace/사이드/taska/backend
uv run uvicorn app.main:app --reload --port 8000
```

Expected: Server starts, `GET http://localhost:8000/api/health` returns `{"status":"ok"}`

- [ ] **Step 7: Commit**

```bash
git add backend/
git commit -m "feat: initialize backend with FastAPI, SQLite, and config"
```

---

### Task 2: SQLModel Entities

**Files:**
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/models/project.py`
- Create: `backend/app/models/task.py`
- Create: `backend/app/models/agent.py`
- Create: `backend/app/models/workflow.py`
- Create: `backend/app/models/execution.py`
- Test: `backend/tests/test_models.py`

- [ ] **Step 1: Write test for model creation**

```python
# backend/tests/test_models.py
import pytest
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.models import Project, Task, Agent, Workflow, Step, WorkflowRun, StepExecution


@pytest.fixture
async def session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as s:
        yield s


@pytest.mark.asyncio
async def test_create_project(session: AsyncSession):
    project = Project(name="Test Project", description="desc")
    session.add(project)
    await session.commit()
    await session.refresh(project)
    assert project.id is not None
    assert project.name == "Test Project"


@pytest.mark.asyncio
async def test_create_agent(session: AsyncSession):
    agent = Agent(
        name="Spec Writer",
        system_prompt="You are a spec writer.",
        model="claude-sonnet-4-6",
        max_tokens=4096,
        temperature=0.7,
        can_spawn_sub=False,
        max_sub_agents=0,
        default_timeout_ms=300000,
    )
    session.add(agent)
    await session.commit()
    await session.refresh(agent)
    assert agent.id is not None
    assert agent.model == "claude-sonnet-4-6"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd /Users/leeyc/workspace/사이드/taska/backend
uv run pytest tests/test_models.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'app.models'`

- [ ] **Step 3: Implement all model files**

```python
# backend/app/models/project.py
import uuid
from datetime import datetime, timezone

from sqlmodel import SQLModel, Field


class Project(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str
    description: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
```

```python
# backend/app/models/task.py
import enum
import uuid
from datetime import datetime, timezone

from sqlmodel import SQLModel, Field


class TaskStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    paused = "paused"
    done = "done"
    failed = "failed"


class Task(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    project_id: uuid.UUID = Field(foreign_key="project.id")
    title: str
    description: str | None = None
    status: TaskStatus = TaskStatus.pending
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
```

```python
# backend/app/models/agent.py
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlmodel import SQLModel, Field, Column
from sqlalchemy import JSON


class Agent(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str
    system_prompt: str
    model: str
    mcp_servers: list[Any] = Field(default_factory=list, sa_column=Column(JSON))
    skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    tools: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    max_tokens: int = 4096
    temperature: float = 0.7
    can_spawn_sub: bool = False
    max_sub_agents: int = 0
    default_timeout_ms: int = 300000
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
```

```python
# backend/app/models/workflow.py
import uuid
from datetime import datetime, timezone

from sqlmodel import SQLModel, Field


class Workflow(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    task_id: uuid.UUID = Field(foreign_key="task.id", unique=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Step(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    workflow_id: uuid.UUID = Field(foreign_key="workflow.id")
    agent_id: uuid.UUID = Field(foreign_key="agent.id")
    order: int
    timeout_ms: int | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
```

```python
# backend/app/models/execution.py
import enum
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlmodel import SQLModel, Field, Column
from sqlalchemy import JSON


class RunStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    paused = "paused"
    done = "done"
    failed = "failed"


class ExecutionStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    done = "done"
    failed = "failed"
    cancelled = "cancelled"
    skipped = "skipped"


class WorkflowRun(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    workflow_id: uuid.UUID = Field(foreign_key="workflow.id")
    run_number: int
    status: RunStatus = RunStatus.pending
    context: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: datetime | None = None
    finished_at: datetime | None = None


class StepExecution(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    workflow_run_id: uuid.UUID = Field(foreign_key="workflowrun.id")
    step_id: uuid.UUID = Field(foreign_key="step.id")
    parent_execution_id: uuid.UUID | None = Field(default=None, foreign_key="stepexecution.id")
    langfuse_trace_id: str | None = None
    status: ExecutionStatus = ExecutionStatus.pending
    retry_count: int = 0
    input_context: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    output_context: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    artifacts: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    token_usage: dict[str, int] = Field(default_factory=dict, sa_column=Column(JSON))
    estimated_cost: float | None = None
    duration_ms: int | None = None
    error: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
```

```python
# backend/app/models/__init__.py
from app.models.project import Project
from app.models.task import Task, TaskStatus
from app.models.agent import Agent
from app.models.workflow import Workflow, Step
from app.models.execution import WorkflowRun, StepExecution, RunStatus, ExecutionStatus

__all__ = [
    "Project", "Task", "TaskStatus", "Agent",
    "Workflow", "Step", "WorkflowRun", "StepExecution",
    "RunStatus", "ExecutionStatus",
]
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/test_models.py -v
```

Expected: 2 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/models/ backend/tests/
git commit -m "feat: add SQLModel entities for all data models"
```

---

### Task 3: Pydantic Schemas

**Files:**
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/schemas/common.py`
- Create: `backend/app/schemas/project.py`
- Create: `backend/app/schemas/task.py`
- Create: `backend/app/schemas/agent.py`
- Create: `backend/app/schemas/workflow.py`
- Create: `backend/app/schemas/execution.py`

- [ ] **Step 1: Create common schemas (pagination)**

```python
# backend/app/schemas/common.py
from pydantic import BaseModel, Field


class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=100)
    sort: str = "created_at:desc"


class PaginatedResponse[T](BaseModel):
    items: list[T]
    total: int
    page: int
    limit: int
```

- [ ] **Step 2: Create resource schemas**

```python
# backend/app/schemas/project.py
import uuid
from datetime import datetime

from pydantic import BaseModel


class ProjectCreate(BaseModel):
    name: str
    description: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class ProjectResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime
    task_count: int = 0
    running_count: int = 0
```

```python
# backend/app/schemas/task.py
import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.task import TaskStatus


class TaskCreate(BaseModel):
    title: str
    description: str | None = None


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: TaskStatus | None = None


class TaskResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    description: str | None
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
```

```python
# backend/app/schemas/agent.py
import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class AgentCreate(BaseModel):
    name: str
    system_prompt: str
    model: str = "claude-sonnet-4-6"
    mcp_servers: list[Any] = []
    skills: list[str] = []
    tools: list[str] = []
    max_tokens: int = 4096
    temperature: float = 0.7
    can_spawn_sub: bool = False
    max_sub_agents: int = 0
    default_timeout_ms: int = 300000


class AgentUpdate(BaseModel):
    name: str | None = None
    system_prompt: str | None = None
    model: str | None = None
    mcp_servers: list[Any] | None = None
    skills: list[str] | None = None
    tools: list[str] | None = None
    max_tokens: int | None = None
    temperature: float | None = None
    can_spawn_sub: bool | None = None
    max_sub_agents: int | None = None
    default_timeout_ms: int | None = None


class AgentResponse(BaseModel):
    id: uuid.UUID
    name: str
    system_prompt: str
    model: str
    mcp_servers: list[Any]
    skills: list[str]
    tools: list[str]
    max_tokens: int
    temperature: float
    can_spawn_sub: bool
    max_sub_agents: int
    default_timeout_ms: int
    created_at: datetime
    updated_at: datetime
```

```python
# backend/app/schemas/workflow.py
import uuid
from datetime import datetime

from pydantic import BaseModel


class StepCreate(BaseModel):
    agent_id: uuid.UUID
    order: int
    timeout_ms: int | None = None


class StepResponse(BaseModel):
    id: uuid.UUID
    agent_id: uuid.UUID
    order: int
    timeout_ms: int | None
    created_at: datetime


class WorkflowCreate(BaseModel):
    steps: list[StepCreate]


class WorkflowUpdate(BaseModel):
    steps: list[StepCreate]


class WorkflowResponse(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    steps: list[StepResponse] = []
    created_at: datetime
    updated_at: datetime
```

```python
# backend/app/schemas/execution.py
import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.models.execution import RunStatus, ExecutionStatus


class WorkflowRunResponse(BaseModel):
    id: uuid.UUID
    workflow_id: uuid.UUID
    run_number: int
    status: RunStatus
    context: dict[str, Any]
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    step_executions: list["StepExecutionResponse"] = []


class StepExecutionResponse(BaseModel):
    id: uuid.UUID
    workflow_run_id: uuid.UUID
    step_id: uuid.UUID
    parent_execution_id: uuid.UUID | None
    langfuse_trace_id: str | None
    status: ExecutionStatus
    retry_count: int
    input_context: dict[str, Any] | None
    output_context: dict[str, Any] | None
    artifacts: list[str]
    token_usage: dict[str, int]
    estimated_cost: float | None
    duration_ms: int | None
    error: str | None
    started_at: datetime
    finished_at: datetime | None


class InjectRequest(BaseModel):
    message: str
```

```python
# backend/app/schemas/__init__.py
```

- [ ] **Step 3: Commit**

```bash
git add backend/app/schemas/
git commit -m "feat: add Pydantic request/response schemas"
```

---

### Task 4: Project CRUD API

**Files:**
- Create: `backend/app/routers/__init__.py`
- Create: `backend/app/routers/projects.py`
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_projects.py`

- [ ] **Step 1: Write failing tests for project CRUD**

```python
# backend/tests/conftest.py
import pytest
from httpx import ASGITransport, AsyncClient
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import get_session


@pytest.fixture
async def session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    factory = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as s:
        yield s
    await engine.dispose()


@pytest.fixture
async def client(session: AsyncSession):
    async def override_get_session():
        yield session

    app.dependency_overrides[get_session] = override_get_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()
```

```python
# backend/tests/test_projects.py
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_project(client: AsyncClient):
    resp = await client.post("/api/projects", json={"name": "My Project", "description": "test"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "My Project"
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
async def test_get_project(client: AsyncClient):
    create_resp = await client.post("/api/projects", json={"name": "P1"})
    pid = create_resp.json()["id"]
    resp = await client.get(f"/api/projects/{pid}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "P1"


@pytest.mark.asyncio
async def test_update_project(client: AsyncClient):
    create_resp = await client.post("/api/projects", json={"name": "P1"})
    pid = create_resp.json()["id"]
    resp = await client.patch(f"/api/projects/{pid}", json={"name": "Updated"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "Updated"


@pytest.mark.asyncio
async def test_delete_project(client: AsyncClient):
    create_resp = await client.post("/api/projects", json={"name": "P1"})
    pid = create_resp.json()["id"]
    resp = await client.delete(f"/api/projects/{pid}")
    assert resp.status_code == 204
    resp = await client.get(f"/api/projects/{pid}")
    assert resp.status_code == 404
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_projects.py -v
```

Expected: FAIL — routes not found (404)

- [ ] **Step 3: Implement projects router**

```python
# backend/app/routers/projects.py
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, func

from app.database import get_session
from app.models.project import Project
from app.models.task import Task, TaskStatus
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse
from app.schemas.common import PaginatedResponse

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("", status_code=201, response_model=ProjectResponse)
async def create_project(body: ProjectCreate, session: AsyncSession = Depends(get_session)):
    project = Project(**body.model_dump())
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return ProjectResponse(**project.model_dump(), task_count=0, running_count=0)


@router.get("", response_model=PaginatedResponse[ProjectResponse])
async def list_projects(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    sort: str = Query("created_at:desc"),
    session: AsyncSession = Depends(get_session),
):
    offset = (page - 1) * limit
    total_result = await session.exec(select(func.count(Project.id)))
    total = total_result.one()

    # Parse sort parameter (field:direction)
    sort_field, sort_dir = sort.split(":") if ":" in sort else (sort, "desc")
    column = getattr(Project, sort_field, Project.created_at)
    order = column.desc() if sort_dir == "desc" else column.asc()

    result = await session.exec(
        select(Project).order_by(order).offset(offset).limit(limit)
    )
    projects = result.all()

    items = []
    for p in projects:
        task_result = await session.exec(
            select(func.count(Task.id)).where(Task.project_id == p.id)
        )
        task_count = task_result.one()
        running_result = await session.exec(
            select(func.count(Task.id)).where(Task.project_id == p.id, Task.status == TaskStatus.running)
        )
        running_count = running_result.one()
        items.append(ProjectResponse(**p.model_dump(), task_count=task_count, running_count=running_count))

    return PaginatedResponse(items=items, total=total, page=page, limit=limit)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    project = await session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectResponse(**project.model_dump(), task_count=0, running_count=0)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: uuid.UUID, body: ProjectUpdate, session: AsyncSession = Depends(get_session)
):
    project = await session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    update_data = body.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(project, key, value)
    project.updated_at = datetime.now(timezone.utc)
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return ProjectResponse(**project.model_dump(), task_count=0, running_count=0)


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    project = await session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    await session.delete(project)
    await session.commit()
```

- [ ] **Step 4: Mount router in main.py**

Add to `backend/app/main.py`:
```python
from app.routers import projects

app.include_router(projects.router)
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
uv run pytest tests/test_projects.py -v
```

Expected: 5 tests PASS

- [ ] **Step 6: Commit**

```bash
git add backend/
git commit -m "feat: add Project CRUD API with tests"
```

---

### Task 5: Task CRUD API

**Files:**
- Create: `backend/app/routers/tasks.py`
- Create: `backend/tests/test_tasks.py`

- [ ] **Step 1: Write failing tests for task CRUD**

```python
# backend/tests/test_tasks.py
import pytest
from httpx import AsyncClient


@pytest.fixture
async def project_id(client: AsyncClient) -> str:
    resp = await client.post("/api/projects", json={"name": "Test Project"})
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_create_task(client: AsyncClient, project_id: str):
    resp = await client.post(f"/api/projects/{project_id}/tasks", json={"title": "Task 1"})
    assert resp.status_code == 201
    assert resp.json()["title"] == "Task 1"
    assert resp.json()["status"] == "pending"


@pytest.mark.asyncio
async def test_list_tasks(client: AsyncClient, project_id: str):
    await client.post(f"/api/projects/{project_id}/tasks", json={"title": "T1"})
    await client.post(f"/api/projects/{project_id}/tasks", json={"title": "T2"})
    resp = await client.get(f"/api/projects/{project_id}/tasks")
    assert resp.status_code == 200
    assert resp.json()["total"] == 2


@pytest.mark.asyncio
async def test_update_task_status(client: AsyncClient, project_id: str):
    create_resp = await client.post(f"/api/projects/{project_id}/tasks", json={"title": "T1"})
    tid = create_resp.json()["id"]
    resp = await client.patch(f"/api/tasks/{tid}", json={"status": "paused"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "paused"


@pytest.mark.asyncio
async def test_delete_task(client: AsyncClient, project_id: str):
    create_resp = await client.post(f"/api/projects/{project_id}/tasks", json={"title": "T1"})
    tid = create_resp.json()["id"]
    resp = await client.delete(f"/api/tasks/{tid}")
    assert resp.status_code == 204
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_tasks.py -v
```

Expected: FAIL

- [ ] **Step 3: Implement tasks router** (follow same pattern as projects router — CRUD for tasks nested under projects, plus direct task endpoints)

- [ ] **Step 4: Mount router, run tests, verify PASS**

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add Task CRUD API with tests"
```

---

### Task 6: Agent CRUD API

**Files:**
- Create: `backend/app/routers/agents.py`
- Create: `backend/tests/test_agents.py`

- [ ] **Step 1: Write failing tests** (same TDD pattern — create, list, get, update, delete agent)

- [ ] **Step 2: Run tests to verify they fail**

- [ ] **Step 3: Implement agents router**

- [ ] **Step 4: Mount router, run tests, verify PASS**

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add Agent CRUD API with tests"
```

---

### Task 7: Workflow CRUD API

**Files:**
- Create: `backend/app/routers/workflows.py`
- Create: `backend/tests/test_workflows.py`

- [ ] **Step 1: Write failing tests** — create workflow with steps, get workflow, update workflow (reorder steps), trigger run

- [ ] **Step 2: Run tests to verify they fail**

- [ ] **Step 3: Implement workflows router** — POST create (with steps array), GET detail, PUT update (replace steps), POST run (create WorkflowRun)

- [ ] **Step 4: Mount router, run tests, verify PASS**

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add Workflow CRUD and run trigger API with tests"
```

---

## Chunk 2: Frontend Foundation

### Task 8: Frontend Project Setup

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/types/index.ts`

- [ ] **Step 1: Scaffold Vite + React + TypeScript project**

```bash
cd /Users/leeyc/workspace/사이드/taska
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
```

- [ ] **Step 2: Install dependencies**

```bash
npm install @tanstack/react-router @tanstack/react-query tailwindcss @tailwindcss/vite lucide-react @dnd-kit/core @dnd-kit/sortable @dnd-kit/utilities
npm install -D @tanstack/router-plugin @tanstack/router-devtools
```

- [ ] **Step 3: Configure Vite with API proxy and TanStack Router plugin**

```typescript
// frontend/vite.config.ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { TanStackRouterVite } from "@tanstack/router-plugin/vite";

export default defineConfig({
  plugins: [TanStackRouterVite(), react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
      "/ws": { target: "ws://localhost:8000", ws: true },
    },
  },
});
```

- [ ] **Step 4: Configure Tailwind with Plus Jakarta Sans and design tokens**

```css
/* frontend/src/index.css */
@import "tailwindcss";
@import url("https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap");

@theme {
  --font-sans: "Plus Jakarta Sans", sans-serif;
  --color-primary: #4F46E5;
  --color-primary-hover: #4338CA;
  --color-success: #22C55E;
  --color-warning: #F59E0B;
  --color-error: #EF4444;
  --color-surface: #FFFFFF;
  --color-background: #F8FAFC;
  --color-text: #0F172A;
  --color-muted: #64748B;
  --color-border: #E2E8F0;
}
```

- [ ] **Step 5: Create shared TypeScript types**

```typescript
// frontend/src/types/index.ts
export type TaskStatus = "pending" | "running" | "paused" | "done" | "failed";
export type RunStatus = "pending" | "running" | "paused" | "done" | "failed";
export type ExecutionStatus = "pending" | "running" | "done" | "failed" | "cancelled" | "skipped";

export interface Project {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
  task_count: number;
  running_count: number;
}

export interface Task {
  id: string;
  project_id: string;
  title: string;
  description: string | null;
  status: TaskStatus;
  created_at: string;
  updated_at: string;
}

export interface Agent {
  id: string;
  name: string;
  system_prompt: string;
  model: string;
  mcp_servers: unknown[];
  skills: string[];
  tools: string[];
  max_tokens: number;
  temperature: number;
  can_spawn_sub: boolean;
  max_sub_agents: number;
  default_timeout_ms: number;
  created_at: string;
  updated_at: string;
}

export interface Step {
  id: string;
  agent_id: string;
  order: number;
  timeout_ms: number | null;
  created_at: string;
}

export interface Workflow {
  id: string;
  task_id: string;
  steps: Step[];
  created_at: string;
  updated_at: string;
}

export interface StepExecution {
  id: string;
  step_id: string;
  parent_execution_id: string | null;
  status: ExecutionStatus;
  retry_count: number;
  input_context: Record<string, unknown> | null;
  output_context: Record<string, unknown> | null;
  artifacts: string[];
  token_usage: { input_tokens?: number; output_tokens?: number };
  estimated_cost: number | null;
  duration_ms: number | null;
  error: string | null;
  started_at: string;
  finished_at: string | null;
}

export interface WorkflowRun {
  id: string;
  workflow_id: string;
  run_number: number;
  status: RunStatus;
  context: Record<string, unknown>;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  step_executions: StepExecution[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
}

export interface WsMessage {
  event: string;
  data: Record<string, unknown>;
  timestamp: string;
}
```

- [ ] **Step 6: Create API client**

```typescript
// frontend/src/api/client.ts
const BASE_URL = "/api";

export async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || res.statusText);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}
```

- [ ] **Step 7: Create root layout with sidebar**

```typescript
// frontend/src/routes/__root.tsx
import { createRootRoute, Outlet, Link } from "@tanstack/react-router";
import { LayoutDashboard, FolderKanban, Bot, Play, Settings } from "lucide-react";

export const Route = createRootRoute({
  component: RootLayout,
});

function RootLayout() {
  return (
    <div className="flex h-screen bg-background">
      <aside className="w-[200px] bg-surface border-r border-border flex flex-col p-5 shrink-0">
        <h1 className="text-lg font-bold text-primary mb-5 px-2">taska</h1>
        <nav className="flex flex-col gap-0.5">
          <NavLink to="/" icon={<LayoutDashboard size={18} />} label="Dashboard" />
          <NavLink to="/projects" icon={<FolderKanban size={18} />} label="Projects" />
          <NavLink to="/agents" icon={<Bot size={18} />} label="Agents" />
          <NavLink to="/runs" icon={<Play size={18} />} label="Runs" />
        </nav>
        <div className="mt-auto">
          <NavLink to="/settings" icon={<Settings size={18} />} label="Settings" />
        </div>
      </aside>
      <main className="flex-1 overflow-auto p-6">
        <Outlet />
      </main>
    </div>
  );
}

function NavLink({ to, icon, label }: { to: string; icon: React.ReactNode; label: string }) {
  return (
    <Link
      to={to}
      className="flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm text-muted hover:bg-background hover:text-text transition-colors"
      activeProps={{ className: "!bg-[#EEF2FF] !text-primary !font-semibold" }}
    >
      {icon}
      {label}
    </Link>
  );
}
```

- [ ] **Step 8: Verify dev server starts**

```bash
cd /Users/leeyc/workspace/사이드/taska/frontend
npm run dev
```

Expected: Opens at `http://localhost:5173` with sidebar navigation

- [ ] **Step 9: Commit**

```bash
git add frontend/
git commit -m "feat: initialize frontend with React, TanStack Router, Tailwind"
```

---

## Chunk 3: Core UI Pages

### Task 9: API Hooks (projects, tasks, agents)

**Files:**
- Create: `frontend/src/api/projects.ts`
- Create: `frontend/src/api/tasks.ts`
- Create: `frontend/src/api/agents.ts`
- Create: `frontend/src/api/workflows.ts`

- [ ] **Step 1: Create API modules** (apiFetch wrappers for each resource — list, get, create, update, delete)

- [ ] **Step 2: Commit**

---

### Task 10: Dashboard Page

**Files:**
- Create: `frontend/src/routes/index.tsx`
- Create: `frontend/src/components/ui/Badge.tsx`
- Create: `frontend/src/components/ui/Card.tsx`
- Create: `frontend/src/components/ui/Button.tsx`

- [ ] **Step 1: Create shared UI components** (Badge with status variants, Card, Button with variants)

- [ ] **Step 2: Create Dashboard route** — stats cards, project grid, recent runs list. Uses TanStack Query to fetch `/api/projects` and `/api/workflow-runs`.

- [ ] **Step 3: Verify in browser**

- [ ] **Step 4: Commit**

```bash
git commit -m "feat: add Dashboard page with project cards and recent runs"
```

---

### Task 11: Kanban Board

**Files:**
- Create: `frontend/src/routes/projects/$projectId.tsx`
- Create: `frontend/src/components/kanban/KanbanBoard.tsx`
- Create: `frontend/src/components/kanban/KanbanColumn.tsx`
- Create: `frontend/src/components/kanban/KanbanCard.tsx`
- Create: `frontend/src/components/ui/ProgressBar.tsx`

- [ ] **Step 1: Create KanbanCard** — task title, step info, progress bar for running tasks

- [ ] **Step 2: Create KanbanColumn** — column header with title + count badge, droppable area

- [ ] **Step 3: Create KanbanBoard** — 5 columns (Pending/Running/Paused/Done/Failed), dnd-kit DndContext + SortableContext. Drag constraints: only Pending↔Paused allowed. On drop, PATCH task status.

- [ ] **Step 4: Create route** — fetches tasks for projectId, renders KanbanBoard

- [ ] **Step 5: Verify drag-and-drop in browser**

- [ ] **Step 6: Commit**

```bash
git commit -m "feat: add Kanban board with drag-and-drop task management"
```

---

### Task 12: Agent Builder

**Files:**
- Create: `frontend/src/routes/agents/index.tsx`
- Create: `frontend/src/routes/agents/new.tsx`
- Create: `frontend/src/routes/agents/$agentId.tsx`
- Create: `frontend/src/components/agent-builder/AgentForm.tsx`
- Create: `frontend/src/components/agent-builder/McpServerList.tsx`
- Create: `frontend/src/components/agent-builder/TagList.tsx`

- [ ] **Step 1: Create TagList** — reusable tag input for skills and tools (add/remove tags)

- [ ] **Step 2: Create McpServerList** — list MCP servers with status, add/remove

- [ ] **Step 3: Create AgentForm** — 2-column grid form: left (name, model select, system prompt textarea, max tokens, sub-agent toggle), right (MCP servers, skills, tools, temperature slider)

- [ ] **Step 4: Create agent list page** — grid of agent cards, "New Agent" button

- [ ] **Step 5: Create new/edit agent routes** — render AgentForm, POST/PUT on save

- [ ] **Step 6: Commit**

```bash
git commit -m "feat: add Agent builder with form, MCP servers, skills, tools"
```

---

## Chunk 4: Workflow Pipeline UI

### Task 13: Task Detail + Pipeline View

**Files:**
- Create: `frontend/src/routes/tasks/$taskId.tsx`
- Create: `frontend/src/components/pipeline/PipelineView.tsx`
- Create: `frontend/src/components/pipeline/StepCard.tsx`
- Create: `frontend/src/components/pipeline/SubAgentTree.tsx`
- Create: `frontend/src/components/monitoring/ControlButtons.tsx`
- Create: `frontend/src/components/monitoring/LogStream.tsx`

- [ ] **Step 1: Create StepCard** — displays step name, agent, model, status badge, token usage, artifact links. Done=green border, active=indigo border+pulse, pending=gray+opacity

- [ ] **Step 2: Create SubAgentTree** — list of sub-agent executions below parent step card

- [ ] **Step 3: Create PipelineView** — horizontal flex layout: StepCard → arrow → StepCard → arrow → ... Overflow-x auto for many steps.

- [ ] **Step 4: Create ControlButtons** — Pause (warning), Stop (danger), Inject (info) buttons. Inject opens a text input modal.

- [ ] **Step 5: Create LogStream** — dark terminal style div with auto-scroll, colored log lines by event type. Receives WsMessage array.

- [ ] **Step 6: Create task detail route** — header (breadcrumb + controls), PipelineView, LogStream. Fetches task + workflow + latest run.

- [ ] **Step 7: Commit**

```bash
git commit -m "feat: add Task detail page with horizontal pipeline and log stream"
```

---

## Chunk 5: WebSocket & Real-time Monitoring

### Task 14: WebSocket Hook

**Files:**
- Create: `frontend/src/hooks/useWebSocket.ts`
- Create: `frontend/src/hooks/useAgentStream.ts`

- [ ] **Step 1: Create useWebSocket hook** — connects to `ws://localhost:8000/ws/workflow-runs/:runId`, auto-reconnect, returns messages array and connection status

- [ ] **Step 2: Create useAgentStream hook** — wraps useWebSocket, parses WsMessage, categorizes by event type, provides typed accessors (logs, stepUpdates, subAgentEvents)

- [ ] **Step 3: Commit**

---

### Task 15: WebSocket Backend Endpoint

**Files:**
- Create: `backend/app/routers/ws.py`
- Modify: `backend/app/main.py` — mount WS router

- [ ] **Step 1: Write test** — WebSocket connection test

- [ ] **Step 2: Implement ws.py** — FastAPI WebSocket endpoint at `/ws/workflow-runs/{run_id}`. Accepts connection, adds to connection manager (dict of run_id -> set of WebSocket), broadcasts messages.

- [ ] **Step 3: Create ConnectionManager class** — manages active connections per run, broadcast method

- [ ] **Step 4: Commit**

```bash
git commit -m "feat: add WebSocket endpoint for real-time workflow streaming"
```

---

### Task 16: Wire Real-time to Pipeline UI

**Files:**
- Modify: `frontend/src/routes/tasks/$taskId.tsx`
- Modify: `frontend/src/components/monitoring/LogStream.tsx`

- [ ] **Step 1: Connect useAgentStream to task detail page** — when a run is active, subscribe via WebSocket. Update step statuses, append log lines, show sub-agent events in real-time.

- [ ] **Step 2: LogStream receives live messages** — auto-scrolls, formats with timestamps and colors

- [ ] **Step 3: Commit**

```bash
git commit -m "feat: wire WebSocket to pipeline UI for real-time monitoring"
```

---

## Chunk 6: Workflow Engine & Agent Runner

### Task 17: Context Manager Service

**Files:**
- Create: `backend/app/services/context_manager.py`
- Create: `backend/tests/test_context_manager.py`

- [ ] **Step 1: Write failing tests** — create context, append step result, inject message, read context

- [ ] **Step 2: Implement ContextManager** — manages shared context JSON on WorkflowRun. Methods: `initialize(task_input)`, `append_step_result(step_id, summary, artifacts)`, `inject_message(message)`, `get_context()`. All return new dict (immutable pattern).

- [ ] **Step 3: Run tests, verify PASS**

- [ ] **Step 4: Commit**

```bash
git commit -m "feat: add ContextManager for shared workflow context"
```

---

### Task 18: Claude Client Wrapper

**Files:**
- Create: `backend/app/utils/claude_client.py`

- [ ] **Step 1: Implement ClaudeClient** — wraps Anthropic SDK. Methods: `send_message(system_prompt, messages, model, max_tokens, temperature)` → returns response text + token usage. Handles OAuth token.

- [ ] **Step 2: Commit**

```bash
git commit -m "feat: add Claude SDK wrapper with OAuth support"
```

---

### Task 19: File Store Utility

**Files:**
- Create: `backend/app/utils/file_store.py`
- Create: `backend/tests/test_file_store.py`

- [ ] **Step 1: Write failing test** — save artifact, read artifact, list artifacts for a step

- [ ] **Step 2: Implement FileStore** — saves files to `artifacts/{project_id}/{task_id}/{step_id}/`. Methods: `save(project_id, task_id, step_id, filename, content)`, `read(path)`, `list(project_id, task_id, step_id)`.

- [ ] **Step 3: Run tests, verify PASS**

- [ ] **Step 4: Commit**

```bash
git commit -m "feat: add FileStore for artifact management"
```

---

### Task 20: Agent Runner Service

**Files:**
- Create: `backend/app/services/agent_runner.py`
- Create: `backend/tests/test_agent_runner.py`

- [ ] **Step 1: Write failing test** — run agent with mock Claude client, verify output context and token usage

- [ ] **Step 2: Implement AgentRunner** — runs a single agent as an asyncio task. Takes Agent config + input context. Calls ClaudeClient, saves artifacts via FileStore, returns output context + metrics. Supports timeout (cancels after timeout_ms). Broadcasts log lines via callback.

- [ ] **Step 3: Run tests, verify PASS**

- [ ] **Step 4: Commit**

```bash
git commit -m "feat: add AgentRunner for isolated agent execution"
```

---

### Task 21: Workflow Engine Service

**Files:**
- Create: `backend/app/services/workflow_engine.py`
- Create: `backend/tests/test_workflow_engine.py`

- [ ] **Step 1: Write failing test** — run 2-step workflow end-to-end with mock agents, verify both steps execute, context flows, statuses update

- [ ] **Step 2: Implement WorkflowEngine** — orchestrates pipeline execution:
  1. Creates WorkflowRun + StepExecutions
  2. Iterates steps in order
  3. For each step: calls AgentRunner, updates context, records metrics
  4. Supports PAUSE (check flag between steps), STOP (cancel current task), INJECT (append to context)
  5. Broadcasts events via ConnectionManager (WebSocket)
  6. Updates WorkflowRun and Task statuses

- [ ] **Step 3: Run tests, verify PASS**

- [ ] **Step 4: Commit**

```bash
git commit -m "feat: add WorkflowEngine for pipeline orchestration"
```

---

### Task 22: Workflow Control Endpoints

**Files:**
- Create: `backend/app/routers/workflow_runs.py`
- Create: `backend/tests/test_workflow_runs.py`

- [ ] **Step 1: Write failing tests** — pause, resume, stop, inject, retry, skip endpoints

- [ ] **Step 2: Implement workflow_runs router**:
  - `POST /api/workflow-runs/:runId/pause` — sets pause flag on engine
  - `POST /api/workflow-runs/:runId/resume` — clears pause flag, resumes execution
  - `POST /api/workflow-runs/:runId/stop` — cancels running task, cleanup
  - `POST /api/workflow-runs/:runId/inject` — calls ContextManager.inject_message
  - `POST /api/step-executions/:id/retry` — re-runs step, increments retry_count
  - `POST /api/step-executions/:id/skip` — marks step skipped, advances
  - `GET /api/workflow-runs` — paginated list
  - `GET /api/workflow-runs/:runId` — detail with step executions

- [ ] **Step 3: Run tests, verify PASS**

- [ ] **Step 4: Commit**

```bash
git commit -m "feat: add workflow control endpoints (pause/stop/inject/retry/skip)"
```

---

## Chunk 7: Langfuse Integration & Polish

### Task 23: Langfuse Client

**Files:**
- Create: `backend/app/services/langfuse_client.py`

- [ ] **Step 1: Implement LangfuseClient** — wraps Langfuse SDK. Methods:
  - `create_trace(workflow_run_id, task_title)` → trace_id
  - `create_span(trace_id, step_name, agent_name)` → span
  - `log_generation(span, model, input_text, output_text, usage)` → generation
  - Graceful no-op when Langfuse is not configured

- [ ] **Step 2: Integrate into AgentRunner** — log each Claude API call as a Generation

- [ ] **Step 3: Integrate into WorkflowEngine** — create Trace per run, Span per step

- [ ] **Step 4: Commit**

```bash
git commit -m "feat: add Langfuse integration for observability"
```

---

### Task 24: Runs History Page

**Files:**
- Create: `frontend/src/routes/runs.tsx`

- [ ] **Step 1: Create Runs page** — paginated table of all WorkflowRuns. Columns: task title, project name, status badge, steps progress, token usage, duration, timestamp. Click to navigate to task detail.

- [ ] **Step 2: Commit**

```bash
git commit -m "feat: add Runs history page"
```

---

### Task 25: Projects List Page

**Files:**
- Create: `frontend/src/routes/projects/index.tsx`

- [ ] **Step 1: Create Projects list page** — grid of project cards with task counts and status badges. "New Project" button opens a create dialog/modal.

- [ ] **Step 2: Commit**

```bash
git commit -m "feat: add Projects list page"
```

---

### Task 26: Settings API + Page

**Files:**
- Create: `backend/app/routers/settings.py`
- Create: `frontend/src/routes/settings.tsx`

- [ ] **Step 1: Write failing test for settings API**

```python
# backend/tests/test_settings.py
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_settings(client: AsyncClient):
    resp = await client.get("/api/settings")
    assert resp.status_code == 200
    data = resp.json()
    assert "langfuse_host" in data
    assert "artifact_base_path" in data
    assert "default_model" in data


@pytest.mark.asyncio
async def test_update_settings(client: AsyncClient):
    resp = await client.patch("/api/settings", json={"default_model": "claude-opus-4-6"})
    assert resp.status_code == 200
    assert resp.json()["default_model"] == "claude-opus-4-6"
```

- [ ] **Step 2: Run test to verify it fails**

- [ ] **Step 3: Implement settings router** — Settings are stored in a JSON file (`settings.json`) alongside the DB. GET returns current settings, PATCH merges updates. Fields: `langfuse_host`, `langfuse_public_key`, `langfuse_secret_key`, `artifact_base_path`, `default_model`.

- [ ] **Step 4: Create Settings frontend page** — Form with fields for Langfuse config, artifact path, default model. Save button calls PATCH.

- [ ] **Step 5: Mount router, run tests, verify PASS**

- [ ] **Step 6: Commit**

```bash
git commit -m "feat: add Settings API and Settings page"
```

---

### Task 27: Stats Aggregation API (Tokens Today)

**Files:**
- Create: `backend/app/routers/stats.py`

- [ ] **Step 1: Write failing test**

```python
# backend/tests/test_stats.py
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_tokens_today(client: AsyncClient):
    resp = await client.get("/api/stats/tokens-today")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_input_tokens" in data
    assert "total_output_tokens" in data
    assert "estimated_cost" in data
```

- [ ] **Step 2: Implement stats router** — `GET /api/stats/tokens-today` aggregates `StepExecution.token_usage` and `estimated_cost` for all executions started today (UTC). Returns `{ total_input_tokens, total_output_tokens, estimated_cost }`.

- [ ] **Step 3: Wire to Dashboard** — Update Dashboard page (Task 10) to call `/api/stats/tokens-today` for the "Tokens Today" stat card.

- [ ] **Step 4: Commit**

```bash
git commit -m "feat: add tokens-today stats API and wire to Dashboard"
```

---

### Task 28: Sub-agent Spawning Mechanism

**Files:**
- Modify: `backend/app/services/agent_runner.py`
- Modify: `backend/app/services/workflow_engine.py`

This task defines how agents spawn sub-agents during execution.

- [ ] **Step 1: Design sub-agent spawning via tool_use**

The agent's system prompt can include a `spawn_sub_agent` tool definition. When Claude responds with a `tool_use` block for `spawn_sub_agent`, the AgentRunner:
1. Checks `can_spawn_sub` and `max_sub_agents` on the Agent config
2. Creates a child `StepExecution` with `parent_execution_id` pointing to the current execution
3. Runs the sub-agent as a new asyncio task with its own AgentRunner
4. Broadcasts `sub_agent_spawned` WebSocket event
5. Waits for sub-agent completion, then returns results to the parent agent's next message
6. Broadcasts `sub_agent_completed` WebSocket event

- [ ] **Step 2: Write failing test**

```python
# backend/tests/test_sub_agent.py
import pytest
from unittest.mock import AsyncMock, patch

from app.services.agent_runner import AgentRunner


@pytest.mark.asyncio
async def test_sub_agent_spawning():
    """Agent with can_spawn_sub=True can spawn sub-agents via tool_use."""
    runner = AgentRunner(...)
    # Mock Claude to return a spawn_sub_agent tool_use
    # Verify child StepExecution is created with parent_execution_id
    # Verify max_sub_agents is enforced
    pass
```

- [ ] **Step 3: Implement spawn logic in AgentRunner** — Add `_handle_tool_use` method that intercepts `spawn_sub_agent` tool calls. Creates child execution, runs sub-agent, returns result to parent.

- [ ] **Step 4: Add `spawn_sub_agent` tool definition** — Auto-injected into agent's tools list when `can_spawn_sub=True`:
```json
{
  "name": "spawn_sub_agent",
  "description": "Spawn a sub-agent to handle a subtask",
  "input_schema": {
    "type": "object",
    "properties": {
      "agent_id": { "type": "string", "description": "ID of the agent to spawn" },
      "task_description": { "type": "string", "description": "What the sub-agent should do" }
    },
    "required": ["agent_id", "task_description"]
  }
}
```

- [ ] **Step 5: Run tests, verify PASS**

- [ ] **Step 6: Commit**

```bash
git commit -m "feat: add sub-agent spawning via tool_use mechanism"
```

---

### Task 29: STOP Cleanup & PAUSE Graceful Handling

**Files:**
- Modify: `backend/app/services/workflow_engine.py`
- Modify: `backend/app/utils/file_store.py`

- [ ] **Step 1: Implement `_partial` artifact marking on STOP**

When STOP is triggered:
1. Cancel the running asyncio task
2. Scan `artifacts/{project_id}/{task_id}/{step_id}/` for any files modified after `started_at`
3. Rename incomplete files with `_partial` suffix
4. Preserve context at last completed step

```python
# In file_store.py
async def mark_partial_artifacts(project_id, task_id, step_id, started_at):
    """Rename artifacts modified after started_at with _partial suffix."""
    step_dir = self.base_path / str(project_id) / str(task_id) / str(step_id)
    if not step_dir.exists():
        return
    for file in step_dir.iterdir():
        if file.stat().st_mtime > started_at.timestamp() and "_partial" not in file.name:
            new_name = file.stem + "_partial" + file.suffix
            file.rename(step_dir / new_name)
```

- [ ] **Step 2: Implement graceful PAUSE** — PAUSE waits for current Claude API call to complete (don't cancel mid-response), then sets `paused` flag. The engine checks the flag after each API response completes, not between steps only.

- [ ] **Step 3: Write test for STOP cleanup**

- [ ] **Step 4: Write test for graceful PAUSE**

- [ ] **Step 5: Run tests, verify PASS**

- [ ] **Step 6: Commit**

```bash
git commit -m "feat: add STOP cleanup (_partial artifacts) and graceful PAUSE"
```

---

### Task 30: Task List Status Filter + Stub Endpoints for Dashboard

**Files:**
- Modify: `backend/app/routers/tasks.py`
- Modify: `backend/app/routers/workflow_runs.py`

- [ ] **Step 1: Add `?status=` filter to task list endpoint**

```python
@router.get("", response_model=PaginatedResponse[TaskResponse])
async def list_tasks(
    project_id: uuid.UUID,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: TaskStatus | None = Query(None),
    session: AsyncSession = Depends(get_session),
):
    query = select(Task).where(Task.project_id == project_id)
    if status:
        query = query.where(Task.status == status)
    # ... pagination
```

- [ ] **Step 2: Create a stub `GET /api/workflow-runs` endpoint early** (move from Task 22 to be available before Dashboard is built). Returns empty paginated response initially.

- [ ] **Step 3: Commit**

```bash
git commit -m "feat: add task status filter and stub workflow-runs endpoint"
```

---

### Task 31: Final Integration Test

- [ ] **Step 1: Run full backend test suite**

```bash
cd /Users/leeyc/workspace/사이드/taska/backend
uv run pytest --cov=app --cov-report=term-missing -v
```

Expected: 80%+ coverage, all tests PASS

- [ ] **Step 2: Manual E2E test flow**
  1. Start backend: `uv run uvicorn app.main:app --reload`
  2. Start frontend: `cd frontend && npm run dev`
  3. Create project → Create agent → Create task → Add workflow with steps → Run workflow
  4. Verify: Kanban updates, pipeline shows progress, logs stream in real-time
  5. Test: Pause (verify waits for API call), Resume, Stop (verify `_partial` artifacts), Inject, Retry
  6. Test: Sub-agent spawning (agent with `can_spawn_sub=True`)
  7. Test: Settings page (Langfuse config, default model)

- [ ] **Step 3: Commit any fixes**

```bash
git commit -m "fix: integration test fixes"
```
