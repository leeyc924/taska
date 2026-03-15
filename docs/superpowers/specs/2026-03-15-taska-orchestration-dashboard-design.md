# Taska — AI Agent Orchestration Dashboard Design Spec

## Overview

Taska는 사용자가 직접 AI 에이전트 워크플로우를 구성하고 실행하는 웹 대시보드 기반 오케스트레이션 플랫폼이다. 사용자가 프로젝트를 만들고, 태스크를 생성하고, 각 태스크에 워크플로우(에이전트 파이프라인)를 붙여 실행한다. 실행 중에도 실시간 모니터링과 개입이 가능하다.

**핵심 가치**: 사용자가 오케스트레이터. 시스템은 도구.

## Scope

- 개인 프로젝트 (로컬 전용)
- Claude SDK 기반 에이전트 실행 (MVP: API key, 향후 OAuth 지원)
- 범용 태스크 (개발, 리서치, 문서 작성, 데이터 분석 등)

## Out of Scope

- 클라우드 배포, 멀티유저, 인증/권한
- 에이전트 마켓플레이스, 워크플로우 템플릿
- 다중 LLM 백엔드 (Claude 전용)
- 조건부 분기 (Step은 순차 실행만 지원, 조건 분기는 향후 확장)

---

## Architecture

### System Layers

```
┌─────────────────────────────────────────────────────┐
│  Frontend (React SPA)                                │
│  ├─ Dashboard, Kanban, Pipeline, Agent Builder       │
│  └─ WebSocket 실시간 스트리밍                          │
├─────────────────────────────────────────────────────┤
│  Backend (FastAPI)                                   │
│  ├─ REST API (Project/Task/Agent/Workflow CRUD)      │
│  ├─ WebSocket (실시간 로그 스트리밍)                    │
│  ├─ Workflow Engine (파이프라인 실행 제어)              │
│  └─ Agent Runner (프로세스 격리 실행)                   │
├─────────────────────────────────────────────────────┤
│  Data Layer                                          │
│  ├─ SQLite (메타데이터, 요약 메트릭)                    │
│  ├─ File Storage (아티팩트, 컨텍스트)                   │
│  └─ Langfuse (상세 트레이스, 토큰, 레이턴시)            │
├─────────────────────────────────────────────────────┤
│  External                                            │
│  └─ Claude API (Anthropic SDK + OAuth)               │
└─────────────────────────────────────────────────────┘
```

### Design Principles

1. **프로세스 격리** — 각 에이전트는 독립 asyncio Task 또는 subprocess로 실행
2. **서브에이전트 계층** — 에이전트가 서브에이전트를 스폰 가능 (parent_execution_id로 트리 구조)
3. **공유 컨텍스트 + 파일 아티팩트** — 워크플로우 전체가 공유하는 context JSON + 큰 산출물은 파일 참조
4. **실시간 모니터링 + 개입** — WebSocket 스트리밍, STOP/PAUSE/RESUME/RETRY/SKIP/INJECT 제어

---

## Data Model

### Entity Hierarchy

```
Project (1) → (N) Task (1) → (1) Workflow (1) → (N) Step
                                     ↓
                              WorkflowRun (1) → (N) StepExecution
                              (실행 이력 분리)     (parent_execution_id로 서브에이전트 트리)

Agent (독립 엔티티, Step에서 참조)
```

Workflow는 파이프라인 정의(템플릿), WorkflowRun은 실행 인스턴스.
같은 Workflow를 여러 번 실행해도 각 실행 이력이 독립적으로 보존된다.

### Project

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | PK |
| name | str | 프로젝트 이름 |
| description | str (nullable) | 설명 |
| created_at | datetime | 생성 시각 |
| updated_at | datetime | 수정 시각 |

### Task

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | PK |
| project_id | UUID (FK) | 소속 프로젝트 |
| title | str | 태스크 제목 |
| description | str (nullable) | 태스크 설명 |
| status | enum | pending / running / paused / done / failed |
| created_at | datetime | 생성 시각 |
| updated_at | datetime | 수정 시각 |

### Workflow (파이프라인 정의)

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | PK |
| task_id | UUID (FK, unique) | 1:1 태스크 연결 |
| created_at | datetime | 생성 시각 |
| updated_at | datetime | 수정 시각 |

### Step (파이프라인 스텝 정의)

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | PK |
| workflow_id | UUID (FK) | 소속 워크플로우 |
| agent_id | UUID (FK) | 실행할 에이전트 |
| order | int | 실행 순서 (가로 파이프라인에서의 위치) |
| timeout_ms | int (nullable) | 스텝 타임아웃 (ms). null이면 에이전트 기본값 |
| created_at | datetime | 생성 시각 |

### WorkflowRun (실행 인스턴스)

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | PK |
| workflow_id | UUID (FK) | 소속 워크플로우 |
| run_number | int | 실행 번호 (같은 워크플로우 내 순번) |
| status | enum | pending / running / paused / done / failed |
| created_at | datetime | 생성 시각 |
| context | JSON | 공유 컨텍스트 객체 |
| started_at | datetime (nullable) | 실행 시작 |
| finished_at | datetime (nullable) | 실행 완료 |

### Agent

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | PK |
| name | str | 에이전트 이름 |
| system_prompt | str | 시스템 프롬프트 |
| model | str | 모델 ID (claude-opus-4-6, claude-sonnet-4-6 등) |
| mcp_servers | JSON | MCP 서버 설정 배열 |
| skills | JSON | 활성화할 스킬 목록 |
| tools | JSON | 허용할 도구 목록 |
| max_tokens | int | 최대 출력 토큰 |
| temperature | float | 0.0 ~ 1.0 |
| can_spawn_sub | bool | 서브에이전트 스폰 허용 여부 |
| max_sub_agents | int | 최대 서브에이전트 수 |
| default_timeout_ms | int | 기본 타임아웃 (ms, default: 300000 = 5분) |
| deleted_at | datetime (nullable) | Soft delete 시각. null이면 활성. |
| created_at | datetime | 생성 시각 |
| updated_at | datetime | 수정 시각 |

### StepExecution

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | PK |
| workflow_run_id | UUID (FK) | 소속 WorkflowRun |
| step_id | UUID (FK) | 소속 스텝 정의 |
| parent_execution_id | UUID (FK, nullable) | 부모 실행 (서브에이전트 계층) |
| langfuse_trace_id | str (nullable) | Langfuse 트레이스 ID |
| status | enum | pending / running / done / failed / cancelled / skipped |
| retry_count | int | 재시도 횟수 (default: 0) |
| input_context | JSON (nullable) | 스텝 실행 시점의 컨텍스트 스냅샷 |
| output_context | JSON (nullable) | 스텝 결과로 추가된 컨텍스트 |
| artifacts | JSON | 산출물 파일 경로 목록 |
| token_usage | JSON | { input_tokens, output_tokens } |
| estimated_cost | float (nullable) | 추정 비용 (USD) |
| duration_ms | int (nullable) | 소요 시간 |
| error | str (nullable) | 에러 메시지 |
| started_at | datetime | 실행 시작 |
| finished_at | datetime (nullable) | 실행 완료 |

---

## Workflow Engine

### Execution Flow

```
사용자가 태스크 실행 트리거
       ↓
Workflow Engine: status → running
       ↓
Step 1 (order=1) 실행
  ├─ Agent Runner: subprocess로 에이전트 프로세스 시작
  ├─ Claude SDK 호출 (OAuth)
  ├─ 서브에이전트 스폰 가능 (parent_execution_id 연결)
  ├─ 실시간 로그 → WebSocket → 프론트엔드
  ├─ 결과 → context에 append + 아티팩트 파일 저장
  └─ Langfuse에 트레이스 기록
       ↓
Step 2 (order=2) 실행 (context 전달)
       ↓
  ... 반복 ...
       ↓
모든 Step 완료 → WorkflowRun status → done → Task status → done
```

### User Control Actions

| Action | Behavior |
|--------|----------|
| STOP | 현재 에이전트 프로세스 종료. 진행 중 컨텍스트는 마지막 완료 스텝 시점으로 보존. 미완료 아티팩트는 `_partial` 접미사로 마킹. WorkflowRun status → failed. |
| PAUSE | 현재 Claude API 호출이 완료될 때까지 대기 후, 다음 스텝 진행 보류. WorkflowRun status → paused. |
| RESUME | paused 상태의 WorkflowRun을 다음 스텝부터 재개. |
| RETRY | 실패한 StepExecution을 동일 설정으로 재실행. retry_count 증가. |
| SKIP | 현재 스텝을 skipped로 마킹하고 다음 스텝으로 진행. 스킵된 스텝의 output은 빈 객체. |
| INJECT | 실행 중 컨텍스트의 `injected` 배열에 메시지 추가. 현재 실행 중인 에이전트에는 다음 API 호출 시 반영. |

### Shared Context

```json
{
  "task_input": "사용자 원본 요청",
  "step_results": {
    "step_1": {
      "summary": "spec 문서 생성 완료",
      "artifacts": ["artifacts/{project_id}/{task_id}/{run_id}/step_1/spec.md"]
    },
    "step_2": {
      "summary": "구현 계획 수립",
      "artifacts": ["artifacts/{project_id}/{task_id}/{run_id}/step_2/plan.json"]
    }
  },
  "shared_data": {
    "complexity": "medium",
    "entities": 8
  },
  "injected": [
    { "message": "auth 모듈에 집중해주세요", "at_step": "step_2", "timestamp": "..." }
  ]
}
```

---

## Langfuse Integration

### Trace Hierarchy

| Langfuse Concept | Taska Mapping |
|-----------------|---------------|
| Trace | Workflow 실행 1회 |
| Span | Step 실행 1회 |
| Generation | Claude API 호출 1회 |

### Tracked Metrics

- 스텝별 input/output 토큰
- 스텝별 레이턴시 (duration_ms)
- 모델별 사용량 집계
- 에러율, 재시도 횟수

SQLite에는 요약 메트릭만 저장. 상세 프롬프트/응답/중간 단계는 Langfuse에 위임.

---

## UI Design

### Design System

- **Font**: Plus Jakarta Sans
- **Theme**: Light (배경 #F8FAFC, 카드 White, 텍스트 #0F172A)
- **Accent**: Indigo #4F46E5
- **Status Colors**: Success #22C55E, Warning #F59E0B, Error #EF4444, Running #4F46E5
- **Icons**: Lucide React (SVG, no emoji)

### Screens

#### 1. Dashboard

- 통계 카드 (Total Projects, Active Tasks, Running Now, Tokens Today)
- 프로젝트 카드 그리드 (이름, 태스크 수, 상태 뱃지)
- 최근 실행 목록 (상태 인디케이터, 스텝 진행도, 토큰/시간)

#### 2. Kanban Board (Project > Tasks)

- 5개 컬럼: Pending / Running / Paused / Done / Failed
- 칸반 카드: 태스크 제목, 스텝 수, 모델, 워크플로우 미리보기
- Running 카드에 진행률 바
- dnd-kit 기반 드래그 앤 드롭으로 상태 변경
- 드래그 제약: Running/Done/Failed은 시스템이 관리하므로 드롭 불가. 사용자는 Pending↔Paused 간 드래그만 가능. Running으로 전환은 워크플로우 실행 버튼으로만.

#### 3. Task Detail + Workflow Pipeline

- 가로 파이프라인: Step 카드가 좌→우로 나열, 화살표로 연결
- 실행 중 Step에 pulse 애니메이션 + indigo 보더
- 서브에이전트 트리: Step 카드 아래 펼침
- 제어 버튼: Pause / Stop / Inject
- 실시간 로그 스트림 (다크 터미널 스타일)
- 아티팩트 링크 (클릭 시 내용 확인)

#### 4. Agent Builder

- 폼 레이아웃 (2컬럼 그리드)
- 좌측: 이름, 모델 선택, 시스템 프롬프트, max tokens, 서브에이전트 토글
- 우측: MCP 서버 목록 (추가/제거), 스킬 태그, 도구 태그, temperature 슬라이더

### Navigation

```
사이드바 (고정)
├─ Dashboard      → /
├─ Projects       → /projects
│   └─ Kanban     → /projects/:projectId
│       └─ Task   → /tasks/:taskId
├─ Agents         → /agents
│   ├─ New        → /agents/new
│   └─ Edit       → /agents/:agentId
├─ Runs           → /runs
└─ Settings       → /settings
```

---

## Tech Stack

### Frontend

| Package | Version | Purpose |
|---------|---------|---------|
| React | 19 | UI framework |
| TanStack Router | latest | SPA routing (type-safe) |
| TanStack Query | latest | 서버 상태 관리, 캐싱 |
| Tailwind CSS | v4 | 유틸리티 스타일링 |
| Lucide React | latest | SVG 아이콘 |
| dnd-kit | latest | 칸반 드래그 앤 드롭 |
| Vite | latest | 빌드 도구 |
| TypeScript | 5.x | 타입 안전성 |

### Backend

| Package | Version | Purpose |
|---------|---------|---------|
| Python | 3.12+ | 런타임 |
| FastAPI | latest | REST API + WebSocket |
| Anthropic SDK | latest | Claude API (OAuth) |
| SQLModel | latest | ORM (SQLAlchemy + Pydantic 통합) |
| SQLite | built-in | 데이터베이스 |
| Langfuse SDK | latest | 옵저버빌리티 |
| uv | latest | 패키지 매니저 |

---

## Project Structure

### Frontend

```
frontend/
├── src/
│   ├── routes/                 # TanStack Router 페이지
│   │   ├── __root.tsx          # 루트 레이아웃 (사이드바)
│   │   ├── index.tsx           # 대시보드
│   │   ├── projects/
│   │   │   ├── $projectId.tsx  # 칸반 보드
│   │   │   └── index.tsx       # 프로젝트 목록
│   │   ├── tasks/
│   │   │   └── $taskId.tsx     # 태스크 상세 + 파이프라인
│   │   ├── agents/
│   │   │   ├── index.tsx       # 에이전트 목록
│   │   │   ├── new.tsx         # 에이전트 빌더
│   │   │   └── $agentId.tsx    # 에이전트 편집
│   │   └── runs.tsx            # 실행 이력
│   ├── components/
│   │   ├── layout/             # Sidebar, Header
│   │   ├── kanban/             # KanbanBoard, Column, Card
│   │   ├── pipeline/           # PipelineView, StepCard, SubAgentTree
│   │   ├── agent-builder/      # AgentForm, McpServerList, SkillTagList
│   │   ├── monitoring/         # LogStream, ControlButtons
│   │   └── ui/                 # Badge, Button, Card, ProgressBar
│   ├── hooks/                  # useWebSocket, useAgentStream
│   ├── api/                    # API 클라이언트 (projects, tasks, agents, workflows)
│   └── types/                  # 공유 타입 정의
├── vite.config.ts
├── tailwind.config.ts
└── package.json
```

### Backend

```
backend/
├── app/
│   ├── main.py                 # FastAPI 앱 엔트리
│   ├── config.py               # 설정 (SQLite 경로, OAuth)
│   ├── database.py             # SQLite 연결 + 세션
│   ├── models/                 # SQLModel 엔티티
│   │   ├── project.py
│   │   ├── task.py
│   │   ├── workflow.py
│   │   ├── step.py
│   │   ├── agent.py
│   │   └── execution.py
│   ├── routers/                # API 엔드포인트
│   │   ├── projects.py
│   │   ├── tasks.py
│   │   ├── agents.py
│   │   ├── workflows.py
│   │   └── ws.py               # WebSocket
│   ├── services/               # 비즈니스 로직
│   │   ├── workflow_engine.py  # 파이프라인 실행 엔진
│   │   ├── agent_runner.py     # 에이전트 프로세스 관리
│   │   ├── context_manager.py  # 공유 컨텍스트
│   │   └── langfuse_client.py  # Langfuse 연동
│   ├── schemas/                # Pydantic 스키마
│   └── utils/
│       ├── claude_client.py    # Claude SDK 래퍼
│       └── file_store.py       # 아티팩트 파일 관리
├── artifacts/                  # 실행 아티팩트 저장소
├── pyproject.toml
└── alembic/                    # DB 마이그레이션
```

---

## API Endpoints

### Projects
- `GET /api/projects` — 프로젝트 목록
- `POST /api/projects` — 프로젝트 생성
- `GET /api/projects/:id` — 프로젝트 상세
- `PATCH /api/projects/:id` — 프로젝트 수정
- `DELETE /api/projects/:id` — 프로젝트 삭제

### Tasks
- `GET /api/projects/:projectId/tasks` — 태스크 목록
- `POST /api/projects/:projectId/tasks` — 태스크 생성
- `GET /api/tasks/:id` — 태스크 상세 (워크플로우 포함)
- `PATCH /api/tasks/:id` — 태스크 수정 (상태 변경 = 칸반 드래그)
- `DELETE /api/tasks/:id` — 태스크 삭제

### Agents
- `GET /api/agents` — 에이전트 목록
- `POST /api/agents` — 에이전트 생성
- `GET /api/agents/:id` — 에이전트 상세
- `PUT /api/agents/:id` — 에이전트 수정
- `DELETE /api/agents/:id` — 에이전트 삭제

### Workflows
- `POST /api/tasks/:taskId/workflow` — 워크플로우 생성 (스텝 배열 포함)
- `GET /api/workflows/:id` — 워크플로우 상세 (스텝 정의 포함)
- `PUT /api/workflows/:id` — 워크플로우 수정 (스텝 추가/제거/순서 변경)
- `POST /api/workflows/:id/run` — 워크플로우 실행 (새 WorkflowRun 생성)
- `POST /api/workflow-runs/:runId/pause` — 일시정지
- `POST /api/workflow-runs/:runId/resume` — 재개
- `POST /api/workflow-runs/:runId/stop` — 중지
- `POST /api/workflow-runs/:runId/inject` — 컨텍스트 주입 `{ "message": str }`
- `POST /api/step-executions/:id/retry` — 스텝 재시도
- `POST /api/step-executions/:id/skip` — 스텝 건너뛰기

### WebSocket
- `WS /ws/workflow-runs/:runId` — 실행 실시간 스트리밍

WebSocket 메시지 포맷:
```json
{
  "event": "step_started | step_completed | step_failed | log_line | context_updated | sub_agent_spawned | sub_agent_completed",
  "data": { ... },
  "timestamp": "ISO 8601"
}
```

### Runs
- `GET /api/workflow-runs` — 전체 실행 이력 (페이지네이션: `?page=1&limit=20&status=failed`)
- `GET /api/workflow-runs/:runId` — 실행 상세 (StepExecution 배열 포함)

### Settings
- `GET /api/settings` — 설정 조회 (Langfuse URL, 아티팩트 경로, 기본 모델)
- `PATCH /api/settings` — 설정 수정

### 공통 쿼리 파라미터 (목록 API)
모든 목록 API는 `?page=1&limit=20&sort=created_at:desc` 지원.
태스크 목록은 추가로 `?status=running` 필터 지원.

---

## State Machine

### Task Status Transitions

```
pending → running   (워크플로우 실행 시)
running → paused    (WorkflowRun이 paused되면)
running → done      (최신 WorkflowRun이 done이면)
running → failed    (최신 WorkflowRun이 failed이면)
paused → running    (WorkflowRun resume 시)
paused → pending    (칸반 드래그)
done → running      (워크플로우 재실행 시)
failed → running    (워크플로우 재실행 시)
pending ↔ paused    (칸반 드래그 — 사용자 직접 전환 가능)
```

Task.status는 최신 WorkflowRun의 상태를 반영한다. 새 run이 시작되면 Task도 running으로.

### WorkflowRun Status Transitions

```
pending → running   (엔진이 첫 스텝 시작)
running → paused    (PAUSE 액션)
running → failed    (STOP 액션 또는 스텝 실패)
running → done      (모든 스텝 완료)
paused → running    (RESUME 액션)
```

### StepExecution Status Transitions

```
pending → running   (엔진이 해당 스텝 시작)
running → done      (정상 완료)
running → failed    (에러 또는 타임아웃)
running → cancelled (STOP으로 인한 강제 종료)
pending → cancelled (STOP 시 아직 시작 안 된 스텝)
pending → skipped   (SKIP 액션)
failed → running    (RETRY 액션, retry_count 증가)
```

---

## Referential Integrity & Cascade Rules

### DELETE 규칙

| 대상 | 조건 | 동작 |
|------|------|------|
| Project 삭제 | 실행 중 WorkflowRun 있음 | 409 Conflict 반환. 먼저 STOP 필요. |
| Project 삭제 | 실행 중 없음 | CASCADE: Tasks → Workflows → Steps → WorkflowRuns → StepExecutions + 아티팩트 파일 삭제 |
| Task 삭제 | 실행 중 WorkflowRun 있음 | 409 Conflict |
| Task 삭제 | 실행 중 없음 | CASCADE: Workflow → Steps → WorkflowRuns → StepExecutions |
| Agent 삭제 | Step에서 참조 중 | SOFT DELETE: `deleted_at` 타임스탬프 설정. UI에서 숨김. 기존 Steps/Executions 유지. |
| Workflow 삭제 | 실행 중 WorkflowRun 있음 | 409 Conflict |

### Concurrency Rules

- **동일 Workflow 동시 실행 금지**: `POST /api/workflows/:id/run`은 running WorkflowRun이 있으면 409 반환
- **STOP + INJECT 동시**: STOP이 우선. STOP 처리 중 INJECT는 무시 (WorkflowRun이 이미 failed)
- **아티팩트 경로 충돌 방지**: 경로를 `artifacts/{project_id}/{task_id}/{run_id}/{step_id}/`로 변경하여 run별 격리

---

## Context Lifecycle

### 초기화

`POST /api/workflows/:id/run` 호출 시 WorkflowRun 생성과 함께 context 초기화:

```json
{
  "task_input": "<Task.description 복사>",
  "step_results": {},
  "shared_data": {},
  "injected": [],
  "messages": []
}
```

### 스텝 실행 후

```json
{
  "step_results": {
    "<step.id>": {
      "summary": "<에이전트 출력 요약>",
      "artifacts": ["artifacts/.../output.md"]
    }
  }
}
```

### INJECT 시

`injected` 배열에 append. 실행 중인 에이전트의 다음 Claude API 응답 턴에 시스템 메시지로 주입.

---

## Edge Cases

| 상황 | 동작 |
|------|------|
| Workflow에 0개 step | `POST /api/workflows/:id/run` 즉시 done (빈 context) |
| 모든 step이 SKIP됨 | WorkflowRun status → done. context는 빈 step_results |
| RETRY 중 workflow가 running이 아닌 경우 | failed 상태의 WorkflowRun만 RETRY 가능. running이면 409 |
| PAUSE 중 서브에이전트 실행 중 | 서브에이전트 완료 대기 → 부모 스텝 완료 → paused |
| `run_number` 생성 | `SELECT MAX(run_number) + 1 WHERE workflow_id = ?` (트랜잭션 내) |

---

## Error Handling

### Agent Execution Errors
- Claude API 오류 → StepExecution.error에 기록, Step status → failed
- 타임아웃 → 설정된 시간 초과 시 asyncio task 취소
- 서브에이전트 실패 → 부모 에이전트에 알림, 부모가 판단

### Workflow Level
- Step 실패 시 WorkflowRun 전체 중단 (사용자가 RETRY 또는 SKIP 선택)
- INJECT로 컨텍스트 보정 후 재시도 가능

---

## Testing Strategy

### Backend
- Unit: 서비스 레이어 (workflow_engine, agent_runner, context_manager)
- Integration: API 엔드포인트 + SQLite
- 목표: 80%+ 커버리지

### Frontend
- Unit: 컴포넌트 (Vitest + Testing Library)
- Integration: 화면 단위 (API mock)
- E2E: 칸반 드래그, 워크플로우 실행 흐름 (Playwright)

---

## Phase 2: 고도화 기능

Phase 1 (위 내용) 완료 후 추가하는 고급 기능들.

### 1. 스마트 모델 라우팅

Agent model 필드에 `auto` 옵션 추가. 프롬프트 복잡도를 분석하여 최적 모델을 자동 선택한다.

**동작 방식:**
- 프롬프트 길이, 구조, 추론 키워드 유무를 기반으로 복잡도 분류 (simple/medium/complex)
- simple → Haiku, medium → Sonnet, complex → Opus
- RouteLLM 라이브러리 활용 (pip install routellm)
- 라우팅 결정을 StepExecution metadata에 기록하여 비용 vs 품질 추적

**데이터 모델 추가:**

| Entity | Field | Type | Description |
|--------|-------|------|-------------|
| StepExecution | routing_decision | JSON (nullable) | `{ requested: "auto", routed_to: "claude-haiku-4-5", reason: "simple_prompt" }` |

**Agent Builder 변경:**
- Model 선택 드롭다운에 `auto (smart routing)` 옵션 추가
- 라우팅 결정 이력을 Runs 상세에서 확인 가능

### 2. 프롬프트 버전 관리 + A/B 테스트

Agent의 system_prompt를 Langfuse Prompt Management와 연동. 프롬프트 버전 관리, 비교, 롤백을 지원한다.

**동작 방식:**
- Agent에 `prompt_name` + `prompt_label` 필드 추가 (기존 `system_prompt` 대신 또는 병행)
- Langfuse에서 프롬프트를 이름으로 가져오고, label로 A/B 분기 (e.g., `prod-a`, `prod-b`)
- 모든 trace에 프롬프트 버전이 자동 태깅됨
- Runs 페이지에서 프롬프트 버전별 메트릭 비교 (토큰, 비용, 레이턴시, 품질 스코어)

**데이터 모델 추가:**

| Entity | Field | Type | Description |
|--------|-------|------|-------------|
| Agent | prompt_name | str (nullable) | Langfuse 프롬프트 이름. null이면 system_prompt 직접 사용 |
| Agent | prompt_label | str (nullable) | Langfuse 프롬프트 라벨 (prod, staging, test 등) |

**UI 변경:**
- Agent Builder에 "Prompt Source" 토글: Direct (직접 입력) / Langfuse (이름+라벨)
- Agent Builder에 "Prompt History" 탭 추가 (버전 diff 표시)
- Runs 페이지에 프롬프트 버전 필터 + 비교 뷰

### 3. AI 워크플로우 자동 설계

태스크 설명만 입력하면 Claude가 최적 워크플로우를 자동 생성한다.

**동작 방식:**
1. 사용자가 태스크 설명 입력 (예: "경쟁사 가격 조사 후 비교 보고서 작성")
2. Claude API 호출 — 컨텍스트로 기존 Agent 목록 + MCP 서버 목록 전달
3. Claude가 Step 배열을 structured output으로 반환 (`agent_id`, `order`, `timeout_ms`)
4. 생성된 파이프라인을 미리보기 모드로 표시
5. 사용자가 수정 후 저장

**API:**
- `POST /api/workflows/generate` — `{ task_description: str }` → `{ steps: StepCreate[] }`

**UI:**
- Task Detail에 "Generate Workflow" 버튼 추가
- 생성된 파이프라인을 PipelineView로 미리보기
- 각 스텝을 수정/삭제/추가한 후 "Save Workflow" 클릭

### 4. Replay & 디버그

완료된 WorkflowRun을 step-by-step 재생. 각 시점의 컨텍스트, 프롬프트, 응답을 확인하고, 특정 스텝부터 다시 실행할 수 있다.

**동작 방식:**
- Runs 상세 페이지에 "Replay" 모드 토글
- 타임라인 슬라이더로 스텝을 순서대로 탐색
- 각 스텝에서 표시: `input_context` → 에이전트 프롬프트 → 응답 → `output_context` diff
- Langfuse trace 링크로 전체 프롬프트/응답 확인
- "Re-run from here" 버튼: 선택한 스텝의 `input_context` 스냅샷을 초기 컨텍스트로 새 WorkflowRun 생성

**API:**
- `POST /api/workflows/:id/run-from-step` — `{ step_order: int, context_snapshot: JSON }` → 새 WorkflowRun

**UI:**
- Pipeline 뷰에 Replay 모드 토글
- 스텝 클릭 시 컨텍스트 diff 패널 표시
- "Re-run from here" 버튼

### 5. 에이전트 평가 & 스코어링

에이전트 출력의 품질을 자동/수동으로 평가. 에이전트별 효과성을 추적한다.

**동작 방식:**
- **수동 평가**: Pipeline 뷰에서 각 스텝 결과에 thumbs up/down
- **자동 평가**: LLM-as-judge — Haiku로 출력을 태스크 설명 대비 채점 (relevance, accuracy, completeness)
- 스코어를 StepExecution에 기록
- Agent 목록 페이지에서 에이전트별 평균 스코어 표시
- 모델 라우팅의 임계값 조정에 스코어 활용

**데이터 모델 추가:**

| Entity | Field | Type | Description |
|--------|-------|------|-------------|
| StepExecution | quality_score | float (nullable) | 0.0 ~ 1.0 품질 스코어 |
| StepExecution | score_source | str (nullable) | "manual" / "llm_judge" |
| StepExecution | score_details | JSON (nullable) | `{ relevance: 0.9, accuracy: 0.8, completeness: 0.85 }` |

**API:**
- `POST /api/step-executions/:id/score` — `{ score: float, source: str, details: JSON }`
- `POST /api/step-executions/:id/auto-score` — LLM-as-judge 자동 채점 트리거

### 6. 타임라인 시각화

Pipeline 가로 뷰 옆에 시간축 기반 시각화 추가. 각 스텝의 소요 시간, 병목 구간을 한눈에 파악한다.

**동작 방식:**
- WorkflowRun 상세에 "Timeline" 탭 추가
- 각 StepExecution을 시간축 위의 바(bar)로 표시
- 서브에이전트는 부모 바 아래 중첩 표시
- 바 색상: 상태별 (done=green, running=indigo, failed=red)
- 바 위 호버 시 토큰 사용량, 비용 표시
- CSS Grid 또는 vis-timeline 라이브러리 활용

**UI:**
- Task Detail 페이지에 Pipeline / Timeline 탭 전환
- Timeline 뷰: X축=시간, Y축=스텝 (수직 스택)
- 코스트 워터폴 차트: 스텝별 토큰 비용 스택 바

### 7. 에이전트 간 메시지 패싱

공유 컨텍스트에 구조화된 메시지 큐를 추가하여 step 간 타겟 메시지를 전달한다.

**동작 방식:**
- 공유 컨텍스트에 `messages` 배열 추가
- 각 에이전트는 메시지를 발행할 수 있음: `{ from: "step_1", to: "step_3", type: "attention", content: "..." }`
- 다음 스텝의 에이전트 프롬프트에 자신에게 전달된 메시지를 자동 삽입
- `to: "*"` 로 브로드캐스트 가능

**컨텍스트 확장:**
```json
{
  "messages": [
    { "from": "step_1", "to": "step_3", "type": "attention", "content": "auth 모듈 우선순위 높음" },
    { "from": "step_2", "to": "*", "type": "info", "content": "entity 수가 예상보다 많음" }
  ]
}
```

### 8. MCP Registry 브라우저

Agent Builder에 MCP Registry 검색 패널 추가. 5,800+ 서버 중 필요한 것을 검색/설치한다.

**동작 방식:**
- MCP Registry REST API로 서버 검색 (키워드, 카테고리)
- 검색 결과에서 서버 선택 시 Agent의 `mcp_servers`에 추가
- 로컬에 설치된 MCP 서버 목록을 별도 SQLite 테이블로 관리
- Pipeline 뷰의 StepCard에 해당 에이전트의 MCP 도구 목록 표시

**데이터 모델 추가:**

| Entity | Field | Type | Description |
|--------|-------|------|-------------|
| McpServer (신규) | id | UUID | PK |
| McpServer | name | str | 서버 이름 |
| McpServer | registry_id | str (nullable) | MCP Registry 식별자 |
| McpServer | config | JSON | 서버 설정 (command, args, env 등) |
| McpServer | installed_at | datetime | 설치 시각 |

### 9. 컨텍스트 라이브러리

워크플로우 간 공유 지식 저장소. 개인 RAG 스토어 역할을 한다.

**동작 방식:**
- 이름 붙인 컨텍스트 문서를 저장 (예: "프로젝트 코딩 컨벤션", "API 설계 원칙")
- 워크플로우 생성 시 참조할 컨텍스트 문서 선택 가능
- 선택된 문서 내용이 각 에이전트의 시스템 프롬프트에 자동 append
- 에이전트 실행 결과도 컨텍스트 라이브러리에 저장 가능 (학습된 지식 축적)

**데이터 모델 추가:**

| Entity | Field | Type | Description |
|--------|-------|------|-------------|
| ContextDocument (신규) | id | UUID | PK |
| ContextDocument | name | str | 문서 이름 |
| ContextDocument | content | str | 문서 내용 |
| ContextDocument | tags | JSON | 태그 목록 |
| ContextDocument | created_at | datetime | 생성 시각 |
| ContextDocument | updated_at | datetime | 수정 시각 |

**API:**
- `GET /api/context-library` — 문서 목록
- `POST /api/context-library` — 문서 생성
- `GET /api/context-library/:id` — 문서 상세
- `PUT /api/context-library/:id` — 문서 수정
- `DELETE /api/context-library/:id` — 문서 삭제

**Workflow 연동:**
- Step에 `context_document_ids: UUID[]` 필드 추가
- 해당 스텝의 에이전트 실행 시 선택된 문서 내용을 시스템 프롬프트에 포함
