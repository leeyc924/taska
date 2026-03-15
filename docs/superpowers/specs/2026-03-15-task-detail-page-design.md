# Task 상세 페이지 고도화 설계

## 개요

기존 Task 상세 페이지(`/tasks/:taskId`)를 고도화하여, Workflow를 직접 편집(agent 추가/삭제/순서 변경)할 수 있는 기능을 추가한다.

### 현재 상태

기존 `TaskDetailPage` 구현:
- Header: breadcrumb, 제목, 설명, 상태 배지, ControlButtons
- Pipeline/Timeline/Cost 탭 (PipelineView, TimelineView, CostWaterfall)
- Workflow가 없으면: "Generate Workflow" 버튼 → WorkflowPreview → 저장
- LogStream: WebSocket 기반 실시간 로그

### 문제점

- Workflow 생성 후 **편집 불가** (agent 추가/삭제/순서 변경 없음)
- AI 추천 결과를 프리뷰로 보여준 뒤 "저장" 해야 반영 → 바로 반영으로 변경
- Task 제목/설명 인라인 편집 불가
- 칸반 카드 클릭으로 상세 페이지 진입 불가 (드래그만 가능)

## 결정 사항

| 항목 | 결정 |
|------|------|
| 접근 방식 | 기존 페이지 리디자인 (신규 생성 아님) |
| 레이아웃 | 2컬럼 반응형 (768px breakpoint) |
| AI 추천 | 결과를 바로 스텝 리스트에 반영 (프리뷰 단계 제거) |
| 스텝 수정 | 순서 변경(⬆⬇), 삭제(✕) 직접 조작 |
| Agent 추가 | 드롭다운에서 등록된 agent 선택 |
| Task 레벨 skills/MCP | 없음 (agent 레벨에서 관리) |
| 기존 컴포넌트 | PipelineView, TimelineView, CostWaterfall, ControlButtons, LogStream 유지 |

## 페이지 레이아웃

### Desktop (769px 이상)

```
┌──────────────────────────────────────────────────────┐
│ ← 프로젝트로 돌아가기 > Task 제목           [pending] │
├────────────────────────────┬─────────────────────────┤
│  좌측: Task 정보 + 모니터링  │  우측: Workflow 편집     │
│                            │                         │
│  제목 (인라인 편집)          │  [✨ AI 추천 생성]       │
│  설명 (인라인 편집)          │                         │
│                            │  ┌─ 1. code-analyzer  ✕ ┐│
│  ─────────────             │  │   ↕                   ││
│  Pipeline │ Timeline │ Cost│  ├─ 2. refactorer     ✕ ┤│
│  ┌─────────────────────┐   │  │   ↕                   ││
│  │ step1 → step2 → ... │   │  └─ 3. test-writer   ✕ ┘│
│  └─────────────────────┘   │                         │
│                            │  [Agent 선택 ▾] [추가]   │
│  ControlButtons (실행 중)   │                         │
│                            │  [▶ 워크플로우 실행]      │
│  ─────────────             │                         │
│  Logs                      │  ─────────────          │
│  > step1 output ...        │  실행 기록               │
│  > step2 output ...        │  - Run #1 완료 2m 30s   │
│                            │  - Run #2 실행중         │
└────────────────────────────┴─────────────────────────┘
```

### Mobile (768px 이하)

단일 컬럼. Task 정보 → Workflow 편집 → Pipeline/Logs → 실행 기록 순서.

## 컴포넌트 변경

### 수정: TaskDetailPage (`/routes/tasks/$taskId.tsx`)

기존 단일 컬럼 → 2컬럼 반응형 레이아웃으로 변경.

**좌측 컬럼:**
- TaskInfoSection (신규) — 제목/설명 인라인 편집 + 상태 배지
- Pipeline/Timeline/Cost 탭 (기존 유지)
- ControlButtons (기존 유지)
- LogStream (기존 유지)

**우측 컬럼:**
- WorkflowEditor (신규)
- RunHistorySection (신규)

### 신규: TaskInfoSection

- Task 제목, 설명 표시 + 인라인 편집 (클릭하면 input/textarea로 전환)
- 편집 완료 시 `updateTask` API 호출
- 상태 배지 (기존 Badge 컴포넌트 재사용)

### 신규: WorkflowEditor

- Workflow 스텝 리스트 렌더링 + 편집 기능
- **Workflow 없는 경우:**
  - 빈 상태 메시지 + "✨ AI 추천 생성" 버튼 강조
  - Task 설명 없으면 설명 입력 유도 메시지
- **AI 추천 생성:**
  - `generateWorkflow(task.description)` 호출
  - 결과를 바로 `createWorkflow(taskId, { steps })` 로 저장 (프리뷰 단계 없음)
  - 기존 WorkflowPreview 컴포넌트 제거
- **스텝 편집:**
  - 순서 변경: ⬆⬇ 버튼 → `updateWorkflow` API로 전체 스텝 교체
  - 삭제: ✕ 버튼 → 해당 스텝 제거 후 `updateWorkflow`
  - 추가: 드롭다운에서 agent 선택 → 마지막 순서로 추가 후 `updateWorkflow`
- **실행:** "▶ 워크플로우 실행" 버튼 → `runWorkflow(workflowId)`

### 신규: WorkflowStepItem

- 개별 스텝: 순서 번호, agent 이름, agent 모델
- 순서 변경 버튼 (⬆⬇), 삭제 버튼 (✕)
- 실행 중인 경우 편집 비활성화

### 신규: AgentDropdown

- `GET /api/agents` 로 agent 목록 로드
- 드롭다운 select 요소로 표시
- 선택 + "추가" 버튼 클릭 시 스텝 추가

### 신규: RunHistorySection

- `GET /api/workflows/:workflowId/runs` 로 실행 기록 로드
- 각 실행: run_number, 상태 배지, 시작 시간, 소요 시간
- 최근 10건 표시 (API가 페이지네이션 미지원이므로 프론트에서 slice)

### 수정: KanbanCard

- 카드 클릭 시 `/tasks/:taskId` 로 네비게이션 추가
- **클릭 vs 드래그 구분:** 드래그 핸들(GripVertical 아이콘)에만 `listeners`/`attributes` 바인딩 (현재 구조 이미 이렇게 되어 있음). 카드 본체에 `onClick` 추가하되, `isDragging` 상태일 때는 네비게이션 차단.

```tsx
// 기존: 드래그 핸들에만 listeners 바인딩 (변경 없음)
<button {...attributes} {...listeners}>
  <GripVertical />
</button>

// 추가: 카드 본체 onClick
<Link
  to="/tasks/$taskId"
  params={{ taskId: task.id }}
  onClick={(e) => { if (isDragging) e.preventDefault(); }}
>
```

## API 변경

### 프론트엔드 수정 필요

`updateTask` API 클라이언트의 HTTP 메서드를 `PUT` → `PATCH`로 수정 (백엔드와 일치시킴):

```typescript
// frontend/src/api/tasks.ts
export function updateTask(id, data) {
  return apiFetch(`/tasks/${id}`, {
    method: "PATCH",  // 기존: PUT → 수정: PATCH
    body: JSON.stringify(data),
  });
}
```

### 기존 API 활용 (백엔드 변경 없음)

- `GET /api/tasks/:taskId` — Task 조회
- `PATCH /api/tasks/:taskId` — Task 수정
- `GET /api/tasks/:taskId/workflow` — Workflow 조회
- `POST /api/tasks/:taskId/workflow` — Workflow 생성
- `PUT /api/workflows/:workflowId` — Workflow 수정 (스텝 교체)
- `POST /api/workflows/generate` — AI 워크플로우 추천
- `POST /api/workflows/:workflowId/run` — 워크플로우 실행
- `GET /api/workflows/:workflowId/runs` — 실행 기록 조회
- `GET /api/agents` — Agent 목록 조회

## Workflow 편집 흐름

1. Task 상세 페이지 진입 (칸반 카드 클릭 또는 직접 URL)
2. **Workflow 없는 경우:**
   - 빈 상태 + "✨ AI 추천 생성" 버튼
   - Task 설명 없으면 → 설명 입력 유도
3. **"AI 추천 생성" 클릭:**
   - `generateWorkflow(task.description)` → 로딩 표시
   - 성공 시 `createWorkflow(taskId, { steps })` → 바로 저장
   - 실패 시 에러 토스트 + 재시도 가능
4. **스텝 편집:**
   - 모든 편집은 `updateWorkflow(workflowId, { steps })` 로 전체 교체
   - 순서 변경: swap 후 order 재계산
   - 삭제: filter 후 order 재계산
   - 추가: append 후 order = 마지막 + 1
5. **실행:**
   - "▶ 워크플로우 실행" → `runWorkflow(workflowId)`
   - 실행 중에는 편집 버튼 비활성화
   - 409 (이미 실행 중) → "이미 실행 중입니다" 토스트

## 에러 처리

| 시나리오 | 처리 |
|---------|------|
| Task 조회 실패 (404) | "Task를 찾을 수 없습니다" 에러 표시 (기존 유지) |
| AI 추천 실패 | 에러 토스트 + 재시도 버튼 |
| Workflow 저장/수정 실패 | 에러 토스트 + 로컬 상태 유지 (데이터 손실 방지) |
| 실행 중복 시도 (409) | "이미 실행 중입니다" 토스트 |
| 실행 중 편집 시도 | 편집 UI 비활성화 (버튼 disabled) |

## 테스트 계획

### Unit Tests
- TaskInfoSection: 렌더링, 편집 모드 토글, 저장 호출
- WorkflowEditor: 빈 상태, 스텝 리스트, AI 추천 호출, 실행 중 편집 비활성화
- WorkflowStepItem: 순서 변경 콜백, 삭제 콜백
- AgentDropdown: agent 목록 렌더링, 선택 이벤트
- RunHistorySection: 실행 기록 렌더링, 최근 10건 제한
- KanbanCard: 클릭 시 네비게이션, 드래그 중 네비게이션 차단

### Integration Tests
- 2컬럼 → 단일 컬럼 반응형 전환 (768px breakpoint)
- Workflow 생성 → 편집 → 실행 전체 흐름 (API mock)
- 실행 중 편집 차단 동작

### E2E Tests
- 칸반 카드 클릭 → 상세 페이지 이동
- AI 추천 → 스텝 편집 (순서 변경, 삭제, 추가) → 실행
