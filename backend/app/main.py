# backend/app/main.py
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.models  # noqa: F401 — register all models with metadata
from app.config import settings
from app.database import init_db
from app.routers import projects
from app.routers.tasks import project_tasks_router, tasks_router
from app.routers.agents import router as agents_router
from app.routers.workflows import task_workflows_router, workflows_router
from app.routers import ws as ws_router
from app.routers.workflow_runs import router as workflow_runs_router
from app.routers.settings import router as settings_router
from app.routers.stats import router as stats_router
from app.routers import workflow_generate
from app.routers.scoring import router as scoring_router
from app.routers.context_library import router as context_library_router
from app.routers.mcp_registry import registry_router as mcp_registry_router
from app.routers.mcp_registry import servers_router as mcp_servers_router
from app.routers.skills import router as skills_router
from app.routers.sub_agents import router as sub_agents_router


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

app.include_router(projects.router)
app.include_router(project_tasks_router)
app.include_router(tasks_router)
app.include_router(agents_router)
app.include_router(task_workflows_router)
app.include_router(workflows_router)
app.include_router(workflow_runs_router)
app.include_router(ws_router.router)
app.include_router(settings_router)
app.include_router(stats_router)
app.include_router(workflow_generate.router)
app.include_router(scoring_router)
app.include_router(context_library_router)
app.include_router(mcp_registry_router)
app.include_router(mcp_servers_router)
app.include_router(skills_router)
app.include_router(sub_agents_router)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
