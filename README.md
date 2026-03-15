# Taska

AI Agent Workflow Orchestration Dashboard.

여러 AI 에이전트를 조합하여 워크플로우 파이프라인을 구성하고, 칸반보드로 실행을 제어하며, 실시간으로 모니터링할 수 있는 웹 대시보드입니다.

## 주요 기능

- **에이전트 빌더** — 시스템 프롬프트, 모델, MCP 서버, 스킬을 설정한 커스텀 AI 에이전트 생성
- **워크플로우 파이프라인** — 여러 에이전트를 순차적으로 연결하는 멀티스텝 파이프라인 구성
- **칸반보드 제어** — Task를 드래그하여 워크플로우 실행/일시정지/재개를 즉시 제어
- **실시간 모니터링** — WebSocket 기반 로그 스트리밍, 스텝별 실행 상태 표시
- **워크플로우 제어** — 실행 중 Pause, Resume, Stop, Inject(사람 개입) 지원
- **컨텍스트 라이브러리** — 에이전트 간 공유 가능한 지식 문서 관리
- **실행 이력** — 모든 워크플로우 실행 기록, 토큰 사용량, 비용 추적
- **Langfuse 연동** — 선택적 관측성(observability) 통합

## 기술 스택

| 영역 | 기술 |
|------|------|
| Backend | Python 3.12+, FastAPI, SQLModel, SQLite (aiosqlite) |
| Frontend | React 19, TypeScript, TanStack Router, React Query |
| UI | Tailwind CSS v4, dnd-kit, Lucide Icons |
| AI | Claude SDK (CLI subprocess), Langfuse |
| 빌드 | Vite 8, Vitest, pytest |

## 프로젝트 구조

```
taska/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 앱 설정
│   │   ├── config.py            # 환경 설정
│   │   ├── database.py          # DB 엔진, 세션
│   │   ├── models/              # SQLModel 엔티티 (Project, Task, Agent, Workflow, ...)
│   │   ├── schemas/             # Pydantic 요청/응답 스키마
│   │   ├── routers/             # API 엔드포인트
│   │   ├── services/            # 비즈니스 로직 (WorkflowEngine, AgentRunner, ContextManager)
│   │   └── utils/               # 유틸리티 (ClaudeClient, FileStore)
│   └── tests/                   # pytest 테스트
├── frontend/
│   └── src/
│       ├── api/                 # API fetch 래퍼
│       ├── types/               # TypeScript 타입 정의
│       ├── hooks/               # 커스텀 훅 (useAgentStream, useToast, ...)
│       ├── components/
│       │   ├── kanban/          # 칸반보드 (KanbanBoard, KanbanColumn, KanbanCard)
│       │   ├── pipeline/        # 파이프라인 뷰 (PipelineView, StepCard, SubAgentTree)
│       │   ├── agent-builder/   # 에이전트 생성/편집 폼
│       │   ├── monitoring/      # 로그 스트림, 컨트롤 버튼
│       │   ├── layout/          # 사이드바 네비게이션
│       │   └── ui/              # 공통 UI (Badge, Toast, ProgressBar)
│       ├── routes/              # TanStack Router 페이지
│       └── utils/               # 유틸리티 (kanban-rules, ...)
└── docs/                        # 설계 문서, 구현 계획
```

## 설치 및 실행

### 사전 요구사항

- Python 3.12+
- Node.js 20+
- Claude CLI (`claude setup-token`으로 인증 설정)

### Backend

```bash
cd backend

# 환경 변수 설정
cp .env.example .env
# .env 파일에서 ANTHROPIC_AUTH_TOKEN 또는 ANTHROPIC_API_KEY 설정

# 의존성 설치
uv sync  # 또는 pip install -e ".[dev]"

# 서버 실행
uvicorn app.main:app --reload
# http://localhost:8000
```

### Frontend

```bash
cd frontend

# 의존성 설치
npm install

# 개발 서버 실행
npm run dev
# http://localhost:5173
```

Frontend 개발 서버는 `/api`와 `/ws` 요청을 `localhost:8000`으로 프록시합니다.

### 환경 변수

| 변수 | 설명 | 기본값 |
|------|------|--------|
| `ANTHROPIC_AUTH_TOKEN` | Claude CLI 인증 토큰 (`claude setup-token`) | — |
| `ANTHROPIC_API_KEY` | Anthropic API 키 (대안) | — |
| `DATABASE_URL` | SQLite DB 경로 | `sqlite+aiosqlite:///./taska.db` |
| `ARTIFACT_BASE_PATH` | 아티팩트 저장 경로 | `./artifacts` |
| `LANGFUSE_PUBLIC_KEY` | Langfuse 공개 키 (선택) | — |
| `LANGFUSE_SECRET_KEY` | Langfuse 비밀 키 (선택) | — |

## 테스트

```bash
# Backend
cd backend
python -m pytest -v                    # 전체 테스트
python -m pytest --cov=app -v          # 커버리지 포함

# Frontend
cd frontend
npx vitest run                         # 전체 테스트
npx vitest run --coverage              # 커버리지 포함
```

## 데이터 모델

```
Project (1) → (N) Task (1) → (1) Workflow (1) → (N) Step
                                       ↓
                               WorkflowRun (1) → (N) StepExecution

Agent (독립, Step에서 참조)
ContextDocument (독립, Step에서 참조)
```

- **Project** — 프로젝트 (Task 그룹)
- **Task** — 작업 단위 (pending → running → paused → done/failed)
- **Agent** — AI 에이전트 정의 (시스템 프롬프트, 모델, MCP 서버 등)
- **Workflow** — Task에 1:1로 연결된 파이프라인 정의
- **Step** — Workflow 내 개별 스텝 (Agent 참조, 실행 순서)
- **WorkflowRun** — Workflow의 실행 인스턴스
- **StepExecution** — 각 Step의 실행 결과 (토큰 사용량, 비용, 소요 시간 등)

## API 개요

| 경로 | 설명 |
|------|------|
| `POST /api/projects` | 프로젝트 생성 |
| `GET /api/projects/{id}/tasks` | Task 목록 (workflow_summary 포함) |
| `POST /api/agents` | 에이전트 생성 |
| `POST /api/tasks/{id}/workflow` | 워크플로우 생성 |
| `POST /api/workflows/{id}/run` | 워크플로우 실행 |
| `POST /api/workflow-runs/{id}/pause` | 일시정지 |
| `POST /api/workflow-runs/{id}/resume` | 재개 |
| `POST /api/workflow-runs/{id}/stop` | 중지 |
| `WS /ws/workflow-runs/{id}` | 실시간 이벤트 스트림 |
| `POST /api/settings/test-connection` | Claude 연결 테스트 |

전체 API는 `http://localhost:8000/docs` (Swagger UI)에서 확인할 수 있습니다.
