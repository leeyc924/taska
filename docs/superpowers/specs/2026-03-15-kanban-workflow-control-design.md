# Kanban Workflow Control Design Spec

## Overview

칸반보드에서 Task를 드래그하면 해당 Task의 Workflow가 자동으로 트리거/제어되는 기능.
기존 Workflow API를 그대로 활용하며, 프론트엔드 칸반 핸들러에서 적절한 API를 호출하는 방식.
백엔드는 Task 목록 API에 workflow 요약 정보를 추가하는 변경이 필요하다.

## Requirements

1. 칸반보드에서 Task 드래그 시 Workflow 실행/일시정지/재개가 자동으로 이루어짐
2. done/failed 상태는 Workflow 실행 결과에 의해서만 자동 전환
3. Workflow가 없는 Task는 running으로 드래그 불가 (토스트 알림)
4. 모든 전환은 확인 다이얼로그 없이 즉시 실행

## Drag Rules

| From | To | Action |
|------|----|--------|
| pending | running | Workflow 없으면 차단 + 토스트("Workflow를 먼저 구성하세요"), 있으면 `POST /api/workflows/{workflowId}/run` |
| pending | paused | 차단 (pending에서는 실행 후 일시정지만 가능) |
| running | paused | `POST /api/workflow-runs/{runId}/pause` |
| paused | running | `POST /api/workflow-runs/{runId}/resume` |
| * | done | 차단 (자동 전환만 허용) |
| * | failed | 차단 (자동 전환만 허용) |
| done | * | 차단 (완료 상태는 이동 불가) |
| failed | * | 차단 (실패 상태는 이동 불가, 재실행은 Task 상세 화면에서 처리) |

### 허용된 전환 요약

- `pending → running` (Workflow 실행 시작)
- `running → paused` (일시정지)
- `paused → running` (재개)

나머지 모든 전환은 차단된다.

### Failed Task 재실행

failed 상태의 Task 재실행은 칸반 드래그가 아닌 Task 상세 화면에서 처리한다.
Task 상세 화면의 기존 컨트롤(Retry 버튼 등)을 통해 Workflow를 다시 실행할 수 있다.

## Architecture

### Approach: Frontend Kanban Handler + Existing APIs

칸반보드의 `onDragEnd` 핸들러에서 드래그 규칙을 검증하고, 해당하는 기존 Workflow API를 호출한다.

### Task Status 동기화

WorkflowEngine이 이미 Task 상태를 자동으로 업데이트한다:
- `execute()` 시작 시: `task.status = TaskStatus.running` (line 73)
- 실행 완료 시: `task.status = TaskStatus.done` (line 252)
- 에러 발생 시: `task.status = TaskStatus.failed` (line 230)

따라서 프론트엔드는 API 호출 후 Task 쿼리를 invalidate하면 최신 상태가 반영된다.
pause/resume의 경우 WorkflowEngine이 run 상태만 변경하므로, Task 상태도 함께 업데이트하도록 백엔드 수정이 필요하다.

### Pause/Resume 시 Task Status 동기화 (백엔드 추가 변경)

현재 pause/resume 엔드포인트는 WorkflowRun 상태만 변경하고 Task 상태는 변경하지 않는다.
다음 변경이 필요하다:

- `POST /api/workflow-runs/{runId}/pause` 처리 시: `task.status = TaskStatus.paused`
- `POST /api/workflow-runs/{runId}/resume` 처리 시: `task.status = TaskStatus.running`

### Pause 비동기 특성

`pause` 엔드포인트는 `{"status": "pause_requested"}`를 반환한다 — 즉시 상태 변경이 아니라 요청이다.
프론트엔드는 optimistic update로 카드를 즉시 paused 컬럼으로 이동하고,
이후 Task 쿼리 invalidation으로 실제 상태를 반영한다.
엔진이 pause를 처리하기 전에 invalidation이 발생하면 카드가 잠시 running으로 돌아갈 수 있으나,
WebSocket step_update 이벤트 수신 시 재 invalidation되므로 최종적으로 올바른 상태가 반영된다.

### Data Flow

```
User drags Task card
  → onDragEnd handler
  → Validate drag rule (isValidTransition function)
  → If invalid: revert position, show toast if needed
  → If valid:
    → For pending→running: check workflow_summary.workflow_id
      → null: revert + toast "Workflow를 먼저 구성하세요"
      → exists: POST /api/workflows/{workflowId}/run
    → For running→paused: POST /api/workflow-runs/{runId}/pause
    → For paused→running: POST /api/workflow-runs/{runId}/resume
  → On API success: invalidate task queries
  → On API failure: revert position + error toast
```

### Required Data in Kanban Context

칸반보드에서 Workflow 제어를 위해 각 Task에 대해 다음 정보가 필요:

1. **Workflow 존재 여부** (`workflow_id`): pending → running 전환 가능 여부 판단
2. **최신 WorkflowRun ID** (`latest_run_id`): pause/resume API 호출에 필요
3. **최신 WorkflowRun 상태** (`latest_run_status`): 현재 상태 확인

**Task 목록 API 확장**

`GET /api/projects/{projectId}/tasks` 응답에 workflow 요약 추가:

```json
{
  "id": "task-uuid",
  "title": "...",
  "status": "pending",
  "workflow_summary": {
    "workflow_id": "wf-uuid | null",
    "latest_run_id": "run-uuid | null",
    "latest_run_status": "pending | running | paused | done | failed | null"
  }
}
```

## Changes Required

### Backend

**`app/schemas/task.py`**: `WorkflowSummary` 스키마 추가

```python
class WorkflowSummary(BaseModel):
    workflow_id: str | None = None
    latest_run_id: str | None = None
    latest_run_status: RunStatus | None = None

class TaskRead(BaseModel):
    # ... existing fields ...
    workflow_summary: WorkflowSummary = WorkflowSummary()
```

**`app/routers/tasks.py`**: Task 목록/단일 조회 시 workflow_summary 포함
- Workflow 테이블 LEFT JOIN으로 workflow_id 조회
- WorkflowRun 테이블에서 최신 run 조회 (ORDER BY created_at DESC LIMIT 1)

**`app/routers/workflow_runs.py`**: pause/resume 시 Task 상태도 함께 업데이트
- pause 엔드포인트: `task.status = TaskStatus.paused`
- resume 엔드포인트: `task.status = TaskStatus.running`

### Frontend

**`src/types/index.ts`**:

```typescript
interface WorkflowSummary {
  workflow_id: string | null;
  latest_run_id: string | null;
  latest_run_status: RunStatus | null;
}

// Task 인터페이스에 추가
interface Task {
  // ... existing fields ...
  workflow_summary: WorkflowSummary;
}
```

**`src/api/workflows.ts`**: API 함수 추가

```typescript
export async function runWorkflow(workflowId: string): Promise<WorkflowRun> {
  const res = await fetch(`${BASE}/api/workflows/${workflowId}/run`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to start workflow");
  return res.json();
}

export async function pauseRun(runId: string): Promise<void> {
  const res = await fetch(`${BASE}/api/workflow-runs/${runId}/pause`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to pause workflow");
}

export async function resumeRun(runId: string): Promise<void> {
  const res = await fetch(`${BASE}/api/workflow-runs/${runId}/resume`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to resume workflow");
}
```

**`src/components/kanban/KanbanBoard.tsx`**:
- `onDragEnd` 핸들러 확장: 드래그 규칙 검증 + API 호출
- `isValidTransition(from, to)` 함수 추출
- Workflow API mutation 추가 (useMutation)
- 토스트 알림: 간단한 자체 토스트 컴포넌트 구현 (외부 라이브러리 없이)

**`src/components/kanban/KanbanColumn.tsx`**:
- `DRAGGABLE_STATUSES` 확장: `["pending", "running", "paused"]` (running 추가)
- done/failed 컬럼은 드롭 대상에서 제외

**`src/components/kanban/KanbanCard.tsx`** (선택적):
- Workflow 유무 시각적 표시 (예: 작은 아이콘)

**`src/components/ui/Toast.tsx`** (신규):
- 간단한 토스트 알림 컴포넌트 (성공/에러/경고)
- 3초 후 자동 소멸
- 화면 우상단 표시

## Error Handling

| Scenario | Behavior |
|----------|----------|
| Workflow 없는 Task를 running으로 드래그 | 원위치 + 토스트 "Workflow를 먼저 구성하세요" |
| API 호출 실패 (네트워크 에러) | 원위치 + 에러 토스트 |
| 이미 running 상태인 Workflow에 run 요청 | 백엔드가 에러 반환 → 원위치 + 토스트 |
| done/failed 컬럼으로 드래그 시도 | dnd-kit droppable disabled로 드롭 불가 |
| done/failed 카드 드래그 시도 | dnd-kit draggable disabled로 드래그 불가 |
| API 호출 중 추가 드래그 시도 | mutation.isPending 동안 드래그 비활성화 |

## Testing

### Unit Tests
- `isValidTransition(from, to)` 함수: 모든 5x5 = 25개 from/to 조합 테스트
- Toast 컴포넌트: 렌더링, 자동 소멸

### Integration Tests (Backend)
- Task 목록 API에 workflow_summary 포함 확인
- pause/resume 시 Task 상태 동기화 확인

### E2E Tests
- pending → running 드래그 → Workflow 실행 시작 확인
- running → paused 드래그 → Workflow 일시정지 확인
- paused → running 드래그 → Workflow 재개 확인
- Workflow 없는 Task 드래그 차단 + 토스트 확인
- done/failed 카드 드래그 불가 확인
