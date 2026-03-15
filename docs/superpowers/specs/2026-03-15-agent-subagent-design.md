# Agent SubAgent 기능 고도화 설계

**Date:** 2026-03-15
**Status:** Draft

## 개요

Taska의 Agent에 SubAgent 기능을 추가하여, 기존에 생성된 Agent를 다른 Agent의 하위 에이전트로 등록하고 활용할 수 있게 한다. Claude Code의 Agent 도구(subagent dispatch)를 활용하며, Claude 자율 호출과 백엔드 오케스트레이션 두 가지 실행 방식을 모두 지원한다.

## 요구사항

- Agent가 다른 Agent를 SubAgent로 등록할 수 있다
- SubAgent별 제약 조건(max_calls, timeout, condition) 설정 가능
- 실행 전략은 부모 Agent 레벨에서 설정: autonomous(Claude 판단), sequential(순차), parallel(병렬)
- SubAgent 중첩 불허 (1단계만)
- SubAgent 실행 결과는 메인 Agent 컨텍스트에 주입
- UI는 기존 Skill Picker와 동일한 모달 패턴 사용
- git worktree를 활용하여 구현

## 기존 시스템과의 관계

### 현재 spawn_sub_agent 메커니즘

현재 `AgentRunner`에는 `can_spawn_sub`, `max_sub_agents`, `SPAWN_SUB_AGENT_TOOL`을 사용한 ad-hoc SubAgent 실행 메커니즘이 존재한다. 이 메커니즘은 실행 시점에 즉석으로 system_prompt와 sub_task를 전달하여 SubAgent를 생성한다.

### 마이그레이션 전략

- 기존 `spawn_sub_agent` 메커니즘은 **유지**한다 (ad-hoc SubAgent 용도).
- 새로운 등록형 SubAgent 시스템은 **추가** 기능으로 구현한다.
- `Agent.can_spawn_sub`는 ad-hoc SubAgent 허용 여부를 계속 제어한다.
- 새로운 `Agent.sub_agent_execution_mode`는 등록된 SubAgent의 실행 전략을 제어한다.
- 장기적으로 등록형 SubAgent가 안정화되면 ad-hoc 방식은 deprecated 검토.

## 1. 데이터 모델

### Agent 모델 확장

| 필드 | 타입 | 설명 |
|------|------|------|
| sub_agent_execution_mode | enum | "autonomous" \| "sequential" \| "parallel" (기본값: "autonomous") |

### AgentSubAgent (관계 테이블)

| 필드 | 타입 | 설명 |
|------|------|------|
| id | UUID | PK |
| parent_agent_id | UUID | FK → Agent.id, 부모 Agent |
| sub_agent_id | UUID | FK → Agent.id, 하위 Agent |
| max_calls | int | 최대 호출 횟수 (기본값: 10) |
| timeout_seconds | int | 타임아웃 초 (기본값: 300) |
| condition | str \| null | 실행 조건 (예: "when research is needed") |
| priority | int | 실행/표시 순서 (기본값: 0, 자동 증가) |
| created_at | datetime | 생성 시각 |
| updated_at | datetime | 수정 시각 |
| deleted_at | datetime \| null | soft-delete 시각 (null이면 활성) |

### 제약 조건

- `parent_agent_id != sub_agent_id` — 자기 자신 참조 불가
- `(parent_agent_id, sub_agent_id)` UNIQUE — 중복 등록 불가
- SubAgent 삭제(soft-delete) 시 관련 관계도 soft-delete 처리
- **1단계 제한 검증**:
  - SubAgent를 가진 Agent(부모)는 다른 Agent의 SubAgent가 될 수 없다
  - 이미 다른 Agent의 SubAgent인 Agent에는 SubAgent를 추가할 수 없다
- 순환 참조 방지: 위 1단계 제한으로 자연스럽게 보장됨

### priority 관리

- SubAgent 추가 시 기존 최대 priority + 1로 자동 할당
- sequential 모드에서 priority 순서로 실행
- UI에서 드래그앤드롭으로 순서 변경 가능

## 2. API 설계

### SubAgent CRUD (Agent 하위 리소스)

```
GET    /api/agents/{agent_id}/sub-agents                    → SubAgent 목록 + 제약 조건
POST   /api/agents/{agent_id}/sub-agents                    → SubAgent 추가
PATCH  /api/agents/{agent_id}/sub-agents/{sub_agent_id}     → 제약 조건 수정
DELETE /api/agents/{agent_id}/sub-agents/{sub_agent_id}     → SubAgent 제거
POST   /api/agents/{agent_id}/sub-agents/reorder             → 순서 일괄 변경
```

경로의 `{sub_agent_id}`는 관계 테이블 ID가 아닌 Agent ID를 사용한다. `(parent_agent_id, sub_agent_id)` 쌍이 UNIQUE이므로 식별에 충분하다.

### Pydantic 스키마

```python
class SubAgentCreate(BaseModel):
    sub_agent_id: UUID
    max_calls: int = Field(10, ge=1, le=100)
    timeout_seconds: int = Field(300, ge=1, le=3600)
    condition: str | None = None

class SubAgentUpdate(BaseModel):
    max_calls: int | None = Field(None, ge=1, le=100)
    timeout_seconds: int | None = Field(None, ge=1, le=3600)
    condition: str | None = None
    priority: int | None = None

class SubAgentReorder(BaseModel):
    ordered_sub_agent_ids: list[UUID]  # 원하는 순서대로 sub_agent_id 나열

class SubAgentResponse(BaseModel):
    sub_agent_id: UUID
    sub_agent_name: str
    sub_agent_description: str | None
    max_calls: int
    timeout_seconds: int
    condition: str | None
    priority: int
```

### 기존 Agent API 확장

```
GET    /api/agents/{agent_id}    → 응답에 sub_agents: list[SubAgentResponse] 포함
```

`PUT /api/agents/{agent_id}`에는 sub_agents 일괄 업데이트를 포함하지 않는다. SubAgent 관리는 전용 CRUD 엔드포인트만 사용하여 단일 진실 소스를 유지한다.

### 검증 로직

- 대상 Agent 존재 여부 확인
- 대상 Agent가 soft-deleted 상태가 아닌지 확인
- 자기 자신 참조 불가
- 중복 등록 불가
- 1단계 제한: 대상 Agent가 이미 SubAgent를 가진 부모인지 확인
- 1단계 제한: 현재 Agent가 이미 다른 Agent의 SubAgent인지 확인

## 3. 프론트엔드 UI

### 컴포넌트 구조

```
AgentForm.tsx (기존)
├── ... (기존 섹션들: system_prompt, model, mcp_servers, skills)
├── SubAgentSection.tsx (신규)
│   ├── SubAgentChips.tsx (칩 목록 + 인라인 편집)
│   └── SubAgentPickerModal.tsx (모달)
```

### TypeScript 타입

```typescript
interface SubAgentConfig {
  sub_agent_id: string
  sub_agent_name: string
  sub_agent_description: string | null
  max_calls: number
  timeout_seconds: number
  condition: string | null
  priority: number
}

// AgentFormData 확장
interface AgentFormData {
  // ... 기존 필드
  sub_agent_execution_mode: 'autonomous' | 'sequential' | 'parallel'
  sub_agents: SubAgentConfig[]
}
```

### SubAgent 섹션

- 기존 Skills 섹션 아래에 배치
- execution_mode 드롭다운 (autonomous / sequential / parallel) — 섹션 상단에 배치
- 선택된 SubAgent는 칩 형태로 표시 (Agent 이름 + condition 요약)
- 칩 클릭 시 아코디언으로 제약 조건 인라인 편집
- "SubAgent 추가" 버튼 → SubAgentPickerModal 오픈

### SubAgent Picker 모달

- SkillPickerModal과 동일한 패턴
- 전체 Agent 목록을 체크박스로 표시
- 필터링 제외 대상:
  - 자기 자신
  - 이미 SubAgent를 가진 Agent (부모 Agent)
  - soft-deleted Agent
- 이미 추가된 SubAgent는 체크된 상태
- 검색 필터 지원

### 제약 조건 편집

- 칩 클릭 → 아코디언 펼침
- 필드: max_calls (숫자), timeout_seconds (숫자), condition (텍스트)

## 4. AgentRunner 실행 로직

### autonomous 모드

시스템 프롬프트에 SubAgent 정보를 자동 삽입:

```
## Available SubAgents

You can dispatch the following subagents using the Agent tool:

- **researcher** (max 5 calls, timeout 120s): 리서치 전문 에이전트.
- **coder** (max 10 calls, timeout 300s): 코드 작성 전문 에이전트.

Condition for "researcher": "when research or data gathering is needed"
```

Claude가 필요 시 Agent 도구로 SubAgent를 호출하면, 백엔드가 해당 SubAgent의 설정(시스템 프롬프트, 모델 등)으로 실행하고 결과를 메인 Agent 컨텍스트에 반환.

**autonomous 모드에서의 제약 조건 적용**: 기존 `_run_sub_agent` 메서드의 tool-use 루프 내에서 등록된 SubAgent 호출을 인터셉트한다. `per_sub_agent_call_count: dict[UUID, int]`로 SubAgent별 호출 횟수를 추적하고, max_calls 초과 시 tool_result로 에러를 반환한다. timeout은 개별 SubAgent 실행 시 `asyncio.wait_for`로 적용한다.

### sequential 모드

1. 메인 Agent 실행 전, SubAgent 목록을 priority 순서로 조회
2. 순서대로 하나씩 실행, 각 결과를 누적
3. **실패 시**: 실패한 SubAgent의 에러 메시지를 기록하고 다음 SubAgent로 계속 진행
4. 모든 결과(성공/실패 포함)를 메인 Agent 시스템 프롬프트에 주입
5. 메인 Agent 실행

### parallel 모드

1. 메인 Agent 실행 전, SubAgent 목록 조회
2. `asyncio.gather(return_exceptions=True)`로 모든 SubAgent를 동시 실행
3. 성공한 결과와 실패 에러를 모두 메인 Agent 시스템 프롬프트에 주입
4. 메인 Agent 실행

### 제약 조건 적용

- **max_calls**: 호출 횟수 카운터 관리, 초과 시 거부
- **timeout_seconds**: `asyncio.wait_for`로 per-SubAgent 타임아웃 적용
- **condition**: autonomous 모드에서만 프롬프트에 조건 명시. sequential/parallel 모드에서는 condition이 null이 아닌 SubAgent도 항상 실행 (condition은 Claude 참고용 힌트)

### 결과 주입 형식

결과는 최대 2000자로 truncate하여 컨텍스트 초과를 방지:

```
## SubAgent Results

### researcher [SUCCESS]
{실행 결과, 최대 2000자}

### coder [FAILED]
Error: Timeout after 300s
```

## 5. 테스트 전략

### 백엔드

- AgentSubAgent 모델 CRUD 단위 테스트
- 자기 참조 방지 검증 테스트
- 1단계 제한 검증 테스트 (부모가 SubAgent가 될 수 없음, SubAgent가 부모가 될 수 없음)
- soft-delete 시 관계 처리 테스트
- AgentRunner SubAgent 실행 통합 테스트 (autonomous/sequential/parallel)
- max_calls, timeout 제약 조건 테스트
- 실패 시 에러 전파 테스트

### 프론트엔드

- SubAgentSection 렌더링 테스트
- SubAgentPickerModal 선택/해제 테스트 (필터링 포함)
- 제약 조건 인라인 편집 테스트
- execution_mode 드롭다운 변경 테스트
- AgentForm에서 SubAgent 데이터 포함 submit 테스트

### 커버리지 목표

80% 이상

## 6. 구현 방식

git worktree를 활용하여 메인 브랜치와 독립적으로 개발.
