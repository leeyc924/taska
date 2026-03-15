# Kanban Workflow Control Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 칸반보드에서 Task 드래그 시 Workflow가 자동으로 실행/일시정지/재개되도록 한다.

**Architecture:** 프론트엔드 칸반 `onDragEnd` 핸들러에서 드래그 규칙을 검증하고, 기존 Workflow API(run/pause/resume)를 호출한다. 백엔드는 Task 목록 API에 `workflow_summary` 필드를 추가하고, pause/resume 시 Task 상태도 함께 업데이트한다.

**Tech Stack:** FastAPI, SQLModel, React 19, TypeScript, dnd-kit, TanStack React Query

**Spec:** `docs/superpowers/specs/2026-03-15-kanban-workflow-control-design.md`

---

## File Structure

### Backend (수정)
- `backend/app/schemas/task.py` — `WorkflowSummary` 스키마 추가, `TaskResponse`에 포함
- `backend/app/routers/tasks.py` — Task 조회 시 workflow_summary 포함 쿼리
- `backend/app/routers/workflow_runs.py` — pause/resume 시 Task 상태 동기화, imports 추가

### Backend (테스트)
- `backend/tests/test_task_workflow_summary.py` — workflow_summary API 테스트
- `backend/tests/test_workflow_runs_task_sync.py` — pause/resume Task 동기화 테스트

### Frontend (수정)
- `frontend/src/types/index.ts` — `WorkflowSummary` 타입, `Task`에 추가
- `frontend/src/api/workflows.ts` — `pauseRun`, `resumeRun` 함수 추가
- `frontend/src/components/kanban/KanbanBoard.tsx` — 드래그 규칙 검증 + API 호출
- `frontend/src/components/kanban/KanbanColumn.tsx` — DRAGGABLE_STATUSES 확장

### Frontend (신규)
- `frontend/src/utils/kanban-rules.ts` — `isValidTransition` 함수 + 단위 테스트
- `frontend/src/components/ui/Toast.tsx` — 토스트 알림 컴포넌트
- `frontend/src/hooks/useToast.ts` — 토스트 상태 관리 훅

### 테스트 참고
- 백엔드 테스트는 `conftest.py`의 `client` fixture를 사용 (in-memory SQLite + dependency override)
- DB 상태 조작이 필요한 경우 `session` fixture를 직접 사용

---

## Chunk 1: Backend — WorkflowSummary API 확장

### Task 1: WorkflowSummary 스키마 + Task API 확장

**Files:**
- Modify: `backend/app/schemas/task.py`
- Modify: `backend/app/routers/tasks.py`
- Create: `backend/tests/test_task_workflow_summary.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/test_task_workflow_summary.py` 생성:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_task_workflow_summary.py -v`
Expected: FAIL — `workflow_summary` 필드가 없음

- [ ] **Step 3: Add WorkflowSummary schema to `backend/app/schemas/task.py`**

Add `RunStatus` import and `WorkflowSummary` class, then add `workflow_summary` field to `TaskResponse`:

```python
import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.task import TaskStatus
from app.models.execution import RunStatus


class TaskCreate(BaseModel):
    title: str
    description: str | None = None


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: TaskStatus | None = None


class WorkflowSummary(BaseModel):
    workflow_id: str | None = None
    latest_run_id: str | None = None
    latest_run_status: RunStatus | None = None


class TaskResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    description: str | None
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    workflow_summary: WorkflowSummary = WorkflowSummary()
```

- [ ] **Step 4: Update `backend/app/routers/tasks.py` — add `_build_task_response` helper**

Targeted changes to `backend/app/routers/tasks.py`:

1. Add imports at the top:

```python
from app.models.workflow import Workflow
from app.models.execution import WorkflowRun
from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse, WorkflowSummary
```

2. Add helper function after router declarations:

```python
async def _build_task_response(session: AsyncSession, task: Task) -> TaskResponse:
    """Build TaskResponse with workflow_summary from DB."""
    wf_result = await session.execute(
        select(Workflow).where(Workflow.task_id == task.id)
    )
    workflow = wf_result.scalars().first()

    if workflow:
        run_result = await session.execute(
            select(WorkflowRun)
            .where(WorkflowRun.workflow_id == workflow.id)
            .order_by(WorkflowRun.created_at.desc())
            .limit(1)
        )
        latest_run = run_result.scalars().first()
        summary = WorkflowSummary(
            workflow_id=str(workflow.id),
            latest_run_id=str(latest_run.id) if latest_run else None,
            latest_run_status=latest_run.status if latest_run else None,
        )
    else:
        summary = WorkflowSummary()

    return TaskResponse(
        **task.model_dump(),
        workflow_summary=summary,
    )
```

3. Update each endpoint's return statement:
   - `create_task`: change `return TaskResponse(**task.model_dump())` → `return await _build_task_response(session, task)`
   - `list_tasks`: change `items=[TaskResponse(**t.model_dump()) for t in tasks]` → `items=[await _build_task_response(session, t) for t in tasks]`
   - `get_task`: change `return TaskResponse(**task.model_dump())` → `return await _build_task_response(session, task)`
   - `update_task`: change `return TaskResponse(**task.model_dump())` → `return await _build_task_response(session, task)`

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd backend && python -m pytest tests/test_task_workflow_summary.py -v`
Expected: ALL PASS

- [ ] **Step 6: Run all existing backend tests for regressions**

Run: `cd backend && python -m pytest -v`
Expected: ALL PASS

- [ ] **Step 7: Commit**

```bash
git add backend/app/schemas/task.py backend/app/routers/tasks.py backend/tests/test_task_workflow_summary.py
git commit -m "feat: add workflow_summary to Task API responses"
```

---

### Task 2: Pause/Resume Task 상태 동기화

**Files:**
- Modify: `backend/app/routers/workflow_runs.py`
- Create: `backend/tests/test_workflow_runs_task_sync.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/test_workflow_runs_task_sync.py` 생성:

```python
import uuid
import pytest
from unittest.mock import MagicMock

from app.models.task import TaskStatus
from app.models.execution import RunStatus, WorkflowRun
from app.models.task import Task
from app.routers.workflow_runs import get_engine


@pytest.mark.asyncio
async def test_pause_run_updates_task_status(client, session):
    """pause 요청 시 Task 상태도 paused로 변경되어야 한다."""
    # Setup: project → task → workflow → run
    proj_res = await client.post("/api/projects", json={"name": "P"})
    project_id = proj_res.json()["id"]

    task_res = await client.post(
        f"/api/projects/{project_id}/tasks", json={"title": "T"}
    )
    task_id = task_res.json()["id"]

    agent_res = await client.post(
        "/api/agents", json={"name": "A", "system_prompt": "test"},
    )
    agent_id = agent_res.json()["id"]

    wf_res = await client.post(
        f"/api/tasks/{task_id}/workflow",
        json={"steps": [{"agent_id": agent_id, "order": 1}]},
    )
    workflow_id = wf_res.json()["id"]

    run_res = await client.post(f"/api/workflows/{workflow_id}/run")
    run_id = run_res.json()["id"]

    # Set run to running state via the shared test session
    run = await session.get(WorkflowRun, uuid.UUID(run_id))
    run.status = RunStatus.running
    session.add(run)
    await session.commit()

    # Mock engine to prevent actual execution
    from app.main import app
    mock_engine = MagicMock()
    app.dependency_overrides[get_engine] = lambda: mock_engine

    try:
        pause_res = await client.post(f"/api/workflow-runs/{run_id}/pause")
        assert pause_res.status_code == 200

        task_get = await client.get(f"/api/tasks/{task_id}")
        assert task_get.json()["status"] == "paused"
    finally:
        app.dependency_overrides.pop(get_engine, None)


@pytest.mark.asyncio
async def test_resume_run_updates_task_status(client, session):
    """resume 요청 시 Task 상태도 running으로 변경되어야 한다."""
    proj_res = await client.post("/api/projects", json={"name": "P"})
    project_id = proj_res.json()["id"]

    task_res = await client.post(
        f"/api/projects/{project_id}/tasks", json={"title": "T"}
    )
    task_id = task_res.json()["id"]

    agent_res = await client.post(
        "/api/agents", json={"name": "A", "system_prompt": "test"},
    )
    agent_id = agent_res.json()["id"]

    wf_res = await client.post(
        f"/api/tasks/{task_id}/workflow",
        json={"steps": [{"agent_id": agent_id, "order": 1}]},
    )
    workflow_id = wf_res.json()["id"]

    run_res = await client.post(f"/api/workflows/{workflow_id}/run")
    run_id = run_res.json()["id"]

    # Set run to paused and task to paused via the shared test session
    run = await session.get(WorkflowRun, uuid.UUID(run_id))
    run.status = RunStatus.paused
    session.add(run)

    task = await session.get(Task, uuid.UUID(task_id))
    task.status = TaskStatus.paused
    session.add(task)
    await session.commit()

    from app.main import app
    mock_engine = MagicMock()
    app.dependency_overrides[get_engine] = lambda: mock_engine

    try:
        resume_res = await client.post(f"/api/workflow-runs/{run_id}/resume")
        assert resume_res.status_code == 200

        task_get = await client.get(f"/api/tasks/{task_id}")
        assert task_get.json()["status"] == "running"
    finally:
        app.dependency_overrides.pop(get_engine, None)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_workflow_runs_task_sync.py -v`
Expected: FAIL — Task 상태가 변경되지 않음

- [ ] **Step 3: Update pause/resume endpoints in `backend/app/routers/workflow_runs.py`**

Targeted changes:

1. Add imports at the top of the file (after existing imports):

```python
from app.models.workflow import Workflow
from app.models.task import Task, TaskStatus
```

2. In `pause_run` function, add Task status sync after `engine.request_pause(str(run_id))`:

```python
    engine.request_pause(str(run_id))

    # Sync task status
    workflow = await session.get(Workflow, run.workflow_id)
    if workflow:
        task = await session.get(Task, workflow.task_id)
        if task:
            task.status = TaskStatus.paused
            task.updated_at = datetime.now(timezone.utc)
            session.add(task)
            await session.commit()

    return {"status": "pause_requested"}
```

3. In `resume_run` function, add Task status sync after `engine.request_resume(str(run_id))`:

```python
    engine.request_resume(str(run_id))

    # Sync task status
    workflow = await session.get(Workflow, run.workflow_id)
    if workflow:
        task = await session.get(Task, workflow.task_id)
        if task:
            task.status = TaskStatus.running
            task.updated_at = datetime.now(timezone.utc)
            session.add(task)
            await session.commit()

    return {"status": "resume_requested"}
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && python -m pytest tests/test_workflow_runs_task_sync.py -v`
Expected: ALL PASS

- [ ] **Step 5: Run all existing backend tests for regressions**

Run: `cd backend && python -m pytest -v`
Expected: ALL PASS

- [ ] **Step 6: Commit**

```bash
git add backend/app/routers/workflow_runs.py backend/tests/test_workflow_runs_task_sync.py
git commit -m "feat: sync Task status on workflow pause/resume"
```

---

## Chunk 2: Frontend — Toast, 드래그 규칙, 칸반 통합

### Task 3: Toast 컴포넌트 + useToast 훅

**Files:**
- Create: `frontend/src/components/ui/Toast.tsx`
- Create: `frontend/src/hooks/useToast.ts`

- [ ] **Step 1: Create useToast hook**

`frontend/src/hooks/useToast.ts`:

```typescript
import { useState, useCallback, useRef } from "react";

export type ToastType = "success" | "error" | "warning";

export interface ToastMessage {
  readonly id: string;
  readonly type: ToastType;
  readonly message: string;
}

const TOAST_DURATION_MS = 3000;

export function useToast() {
  const [toasts, setToasts] = useState<readonly ToastMessage[]>([]);
  const counterRef = useRef(0);

  const addToast = useCallback((type: ToastType, message: string) => {
    counterRef.current += 1;
    const id = `toast-${counterRef.current}`;
    const newToast: ToastMessage = { id, type, message };

    setToasts((prev) => [...prev, newToast]);

    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, TOAST_DURATION_MS);
  }, []);

  const removeToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  return { toasts, addToast, removeToast } as const;
}
```

- [ ] **Step 2: Create Toast component**

`frontend/src/components/ui/Toast.tsx`:

```tsx
import { X } from "lucide-react";
import type { ToastMessage } from "../../hooks/useToast";

const typeStyles: Record<string, string> = {
  success: "bg-green-50 border-green-200 text-green-800",
  error: "bg-red-50 border-red-200 text-red-800",
  warning: "bg-yellow-50 border-yellow-200 text-yellow-800",
};

interface ToastContainerProps {
  readonly toasts: readonly ToastMessage[];
  readonly onRemove: (id: string) => void;
}

export function ToastContainer({ toasts, onRemove }: ToastContainerProps) {
  if (toasts.length === 0) return null;

  return (
    <div className="fixed top-4 right-4 z-50 flex flex-col gap-2">
      {toasts.map((toast) => (
        <div
          key={toast.id}
          className={`flex items-center gap-2 px-4 py-3 rounded-lg border shadow-md text-sm ${typeStyles[toast.type]}`}
        >
          <span className="flex-1">{toast.message}</span>
          <button
            type="button"
            onClick={() => onRemove(toast.id)}
            className="shrink-0 opacity-60 hover:opacity-100"
          >
            <X size={14} />
          </button>
        </div>
      ))}
    </div>
  );
}
```

- [ ] **Step 3: Verify frontend compiles**

Run: `cd frontend && npx tsc --noEmit`
Expected: No errors

- [ ] **Step 4: Commit**

```bash
git add frontend/src/hooks/useToast.ts frontend/src/components/ui/Toast.tsx
git commit -m "feat: add Toast component and useToast hook"
```

---

### Task 4: 드래그 규칙 유틸리티

**Files:**
- Create: `frontend/src/utils/kanban-rules.ts`
- Create: `frontend/src/utils/kanban-rules.test.ts`

- [ ] **Step 1: Create isValidTransition function**

`frontend/src/utils/kanban-rules.ts`:

```typescript
import type { TaskStatus } from "../types";

/**
 * Valid kanban drag transitions:
 * - pending → running: start workflow
 * - running → paused: pause workflow
 * - paused → running: resume workflow
 *
 * Note: pending → running is structurally valid but requires a workflow to exist.
 * The workflow-existence check is done separately in KanbanBoard.
 */
const VALID_TRANSITIONS: ReadonlySet<string> = new Set([
  "pending->running",
  "running->paused",
  "paused->running",
]);

export function isValidTransition(from: TaskStatus, to: TaskStatus): boolean {
  if (from === to) return false;
  return VALID_TRANSITIONS.has(`${from}->${to}`);
}

export type TransitionAction = "run" | "pause" | "resume";

export function getTransitionAction(
  from: TaskStatus,
  to: TaskStatus,
): TransitionAction | null {
  const key = `${from}->${to}`;
  switch (key) {
    case "pending->running":
      return "run";
    case "running->paused":
      return "pause";
    case "paused->running":
      return "resume";
    default:
      return null;
  }
}

/** Statuses from which dragging is allowed */
export const DRAGGABLE_STATUSES: readonly TaskStatus[] = [
  "pending",
  "running",
  "paused",
];

/** Statuses to which dropping is allowed */
export const DROPPABLE_STATUSES: readonly TaskStatus[] = [
  "running",
  "paused",
];
```

- [ ] **Step 2: Write unit tests for kanban rules (all 25 combinations)**

`frontend/src/utils/kanban-rules.test.ts`:

```typescript
import { describe, it, expect } from "vitest";
import { isValidTransition, getTransitionAction, DRAGGABLE_STATUSES, DROPPABLE_STATUSES } from "./kanban-rules";
import type { TaskStatus } from "../types";

const ALL_STATUSES: TaskStatus[] = ["pending", "running", "paused", "done", "failed"];

describe("isValidTransition", () => {
  const validCases: [TaskStatus, TaskStatus][] = [
    ["pending", "running"],
    ["running", "paused"],
    ["paused", "running"],
  ];

  it.each(validCases)("allows %s → %s", (from, to) => {
    expect(isValidTransition(from, to)).toBe(true);
  });

  it("rejects same-status transitions", () => {
    for (const status of ALL_STATUSES) {
      expect(isValidTransition(status, status)).toBe(false);
    }
  });

  it("rejects all invalid transitions", () => {
    const validSet = new Set(validCases.map(([f, t]) => `${f}->${t}`));
    for (const from of ALL_STATUSES) {
      for (const to of ALL_STATUSES) {
        if (from === to) continue;
        if (validSet.has(`${from}->${to}`)) continue;
        expect(isValidTransition(from, to)).toBe(false);
      }
    }
  });
});

describe("getTransitionAction", () => {
  it("returns 'run' for pending → running", () => {
    expect(getTransitionAction("pending", "running")).toBe("run");
  });

  it("returns 'pause' for running → paused", () => {
    expect(getTransitionAction("running", "paused")).toBe("pause");
  });

  it("returns 'resume' for paused → running", () => {
    expect(getTransitionAction("paused", "running")).toBe("resume");
  });

  it("returns null for invalid transitions", () => {
    expect(getTransitionAction("pending", "done")).toBeNull();
    expect(getTransitionAction("done", "pending")).toBeNull();
    expect(getTransitionAction("failed", "running")).toBeNull();
  });
});

describe("status lists", () => {
  it("DRAGGABLE_STATUSES includes pending, running, paused", () => {
    expect(DRAGGABLE_STATUSES).toContain("pending");
    expect(DRAGGABLE_STATUSES).toContain("running");
    expect(DRAGGABLE_STATUSES).toContain("paused");
    expect(DRAGGABLE_STATUSES).not.toContain("done");
    expect(DRAGGABLE_STATUSES).not.toContain("failed");
  });

  it("DROPPABLE_STATUSES includes running, paused only", () => {
    expect(DROPPABLE_STATUSES).toContain("running");
    expect(DROPPABLE_STATUSES).toContain("paused");
    expect(DROPPABLE_STATUSES).not.toContain("done");
    expect(DROPPABLE_STATUSES).not.toContain("failed");
  });
});
```

- [ ] **Step 3: Run the tests**

Run: `cd frontend && npx vitest run src/utils/kanban-rules.test.ts`
Expected: ALL PASS

- [ ] **Step 4: Commit**

```bash
git add frontend/src/utils/kanban-rules.ts frontend/src/utils/kanban-rules.test.ts
git commit -m "feat: add kanban drag rule validation utilities with tests"
```

---

### Task 5: Frontend 타입 + API 함수 추가

**Files:**
- Modify: `frontend/src/types/index.ts`
- Modify: `frontend/src/api/workflows.ts`

- [ ] **Step 1: Add WorkflowSummary type to `frontend/src/types/index.ts`**

Add `WorkflowSummary` interface before `Task`, and add `workflow_summary` field to `Task`:

```typescript
// Add after RunStatus type alias, before Task interface
export interface WorkflowSummary {
  workflow_id: string | null;
  latest_run_id: string | null;
  latest_run_status: RunStatus | null;
}

// Replace existing Task interface
export interface Task {
  id: string;
  project_id: string;
  title: string;
  description: string | null;
  status: TaskStatus;
  created_at: string;
  updated_at: string;
  workflow_summary: WorkflowSummary;
}
```

- [ ] **Step 2: Add pauseRun and resumeRun to `frontend/src/api/workflows.ts`**

Append to end of file:

```typescript
export function pauseRun(runId: string): Promise<{ status: string }> {
  return apiFetch<{ status: string }>(`/workflow-runs/${runId}/pause`, {
    method: "POST",
  });
}

export function resumeRun(runId: string): Promise<{ status: string }> {
  return apiFetch<{ status: string }>(`/workflow-runs/${runId}/resume`, {
    method: "POST",
  });
}
```

- [ ] **Step 3: Verify frontend compiles**

Run: `cd frontend && npx tsc --noEmit`
Expected: No errors

- [ ] **Step 4: Commit**

```bash
git add frontend/src/types/index.ts frontend/src/api/workflows.ts
git commit -m "feat: add WorkflowSummary type and pause/resume API functions"
```

---

### Task 6: KanbanColumn 드래그/드롭 규칙 확장

**Files:**
- Modify: `frontend/src/components/kanban/KanbanColumn.tsx`

- [ ] **Step 1: Update KanbanColumn to use shared rules**

Targeted changes to `frontend/src/components/kanban/KanbanColumn.tsx`:

1. Remove local `DRAGGABLE_STATUSES` constant (line 6)
2. Add import: `import { DRAGGABLE_STATUSES, DROPPABLE_STATUSES } from "../../utils/kanban-rules";`
3. Change `isDroppable` logic: `const isDropTarget = DROPPABLE_STATUSES.includes(status);`
4. Change `isDraggableColumn`: `const isDraggableColumn = DRAGGABLE_STATUSES.includes(status);`
5. Update `useDroppable` disabled prop: `disabled: !isDropTarget`
6. Update empty state text: `{isDropTarget ? "Drop here" : "Empty"}`

- [ ] **Step 2: Verify frontend compiles**

Run: `cd frontend && npx tsc --noEmit`
Expected: No errors

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/kanban/KanbanColumn.tsx
git commit -m "feat: extend KanbanColumn to support running status drag/drop"
```

---

### Task 7: KanbanBoard 드래그 → Workflow 제어 통합

**Files:**
- Modify: `frontend/src/components/kanban/KanbanBoard.tsx`

- [ ] **Step 1: Rewrite KanbanBoard with workflow control logic**

Replace the entire `frontend/src/components/kanban/KanbanBoard.tsx`:

```tsx
import { useState } from "react";
import {
  DndContext,
  closestCenter,
  DragOverlay,
} from "@dnd-kit/core";
import type { DragEndEvent, DragStartEvent } from "@dnd-kit/core";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { KanbanColumn } from "./KanbanColumn";
import { KanbanCard } from "./KanbanCard";
import { ToastContainer } from "../ui/Toast";
import { useToast } from "../../hooks/useToast";
import { runWorkflow, pauseRun, resumeRun } from "../../api/workflows";
import { isValidTransition, getTransitionAction } from "../../utils/kanban-rules";
import type { Task, TaskStatus } from "../../types";

const COLUMN_ORDER: TaskStatus[] = ["pending", "running", "paused", "done", "failed"];

interface KanbanBoardProps {
  readonly tasks: Task[];
  readonly projectId: string;
}

export function KanbanBoard({ tasks, projectId }: KanbanBoardProps) {
  const [activeTask, setActiveTask] = useState<Task | null>(null);
  const queryClient = useQueryClient();
  const { toasts, addToast, removeToast } = useToast();

  const invalidateTasks = () => {
    queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
  };

  const workflowRunMutation = useMutation({
    mutationFn: (workflowId: string) => runWorkflow(workflowId),
    onSuccess: invalidateTasks,
    onError: (err: Error) => addToast("error", err.message),
  });

  const pauseMutation = useMutation({
    mutationFn: (runId: string) => pauseRun(runId),
    onSuccess: invalidateTasks,
    onError: (err: Error) => addToast("error", err.message),
  });

  const resumeMutation = useMutation({
    mutationFn: (runId: string) => resumeRun(runId),
    onSuccess: invalidateTasks,
    onError: (err: Error) => addToast("error", err.message),
  });

  const isMutating =
    workflowRunMutation.isPending ||
    pauseMutation.isPending ||
    resumeMutation.isPending;

  const grouped = COLUMN_ORDER.reduce<Record<TaskStatus, Task[]>>(
    (acc, status) => {
      acc[status] = tasks.filter((t) => t.status === status);
      return acc;
    },
    { pending: [], running: [], paused: [], done: [], failed: [] },
  );

  function handleDragStart(event: DragStartEvent) {
    if (isMutating) return;
    const task = tasks.find((t) => t.id === event.active.id);
    setActiveTask(task ?? null);
  }

  function handleDragEnd(event: DragEndEvent) {
    setActiveTask(null);
    const { active, over } = event;
    if (!over || isMutating) return;

    const taskId = active.id as string;
    const task = tasks.find((t) => t.id === taskId);
    if (!task) return;

    // Determine target column
    let targetStatus: TaskStatus | null = null;
    const overId = over.id as string;
    if (overId.startsWith("column-")) {
      targetStatus = overId.replace("column-", "") as TaskStatus;
    } else {
      const overTask = tasks.find((t) => t.id === overId);
      if (overTask) targetStatus = overTask.status;
    }

    if (!targetStatus || targetStatus === task.status) return;

    // Validate transition (structural check only)
    if (!isValidTransition(task.status, targetStatus)) return;

    const action = getTransitionAction(task.status, targetStatus);
    if (!action) return;

    switch (action) {
      case "run": {
        // Additional check: workflow must exist
        const workflowId = task.workflow_summary?.workflow_id;
        if (!workflowId) {
          addToast("warning", "Workflow를 먼저 구성하세요");
          return;
        }
        workflowRunMutation.mutate(workflowId);
        break;
      }
      case "pause": {
        const runId = task.workflow_summary?.latest_run_id;
        if (!runId) {
          addToast("error", "실행 중인 Workflow가 없습니다");
          return;
        }
        pauseMutation.mutate(runId);
        break;
      }
      case "resume": {
        const runId = task.workflow_summary?.latest_run_id;
        if (!runId) {
          addToast("error", "일시정지된 Workflow가 없습니다");
          return;
        }
        resumeMutation.mutate(runId);
        break;
      }
    }
  }

  return (
    <>
      <DndContext
        collisionDetection={closestCenter}
        onDragStart={handleDragStart}
        onDragEnd={handleDragEnd}
      >
        <div className="grid grid-cols-5 gap-4 overflow-x-auto">
          {COLUMN_ORDER.map((status) => (
            <KanbanColumn key={status} status={status} tasks={grouped[status]} />
          ))}
        </div>

        <DragOverlay>
          {activeTask && <KanbanCard task={activeTask} isDraggable={false} />}
        </DragOverlay>
      </DndContext>

      <ToastContainer toasts={toasts} onRemove={removeToast} />
    </>
  );
}
```

- [ ] **Step 2: Verify the app compiles**

Run: `cd frontend && npx tsc --noEmit`
Expected: No errors

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/kanban/KanbanBoard.tsx
git commit -m "feat: integrate workflow control into kanban drag-and-drop"
```

---

### Task 8: 최종 검증

- [ ] **Step 1: Run all backend tests**

Run: `cd backend && python -m pytest -v`
Expected: ALL PASS

- [ ] **Step 2: Run frontend type check + unit tests**

Run: `cd frontend && npx tsc --noEmit && npx vitest run`
Expected: No errors, ALL PASS

- [ ] **Step 3: Manual verification**

Start backend: `cd backend && uvicorn app.main:app --reload`
Start frontend: `cd frontend && npm run dev`

Verify:
1. pending Task (with workflow) → running 드래그 → Workflow 실행 시작
2. pending Task (no workflow) → running 드래그 → 토스트 "Workflow를 먼저 구성하세요"
3. running Task → paused 드래그 → 일시정지
4. paused Task → running 드래그 → 재개
5. done/failed 카드 드래그 불가
6. done/failed 컬럼으로 드래그 불가
7. API 호출 중 추가 드래그 불가
