# Skill Picker Checkbox UI Design

## Summary

Agent Builder의 스킬 선택 UI를 자유 텍스트 입력(TagList)에서 체크박스 기반 모달 선택으로 변경한다. 백엔드가 `~/.claude/` 디렉토리를 스캔하여 설치된 스킬 목록을 제공하고, 프론트엔드에서 카테고리별 그룹핑 + 검색 + 체크박스 모달로 선택한다.

## Backend: Skill Scan API

### Endpoint

`GET /api/skills`

### 동작

1. `~/.claude/` 하위에서 스킬 파일(`.md`)을 재귀 탐색
2. 각 파일의 YAML frontmatter에서 `name`, `description` 파싱
3. 파일 경로에서 카테고리 추출 (e.g. `plugins/cache/.../superpowers/` → `superpowers`)

### 응답 형태

```json
{
  "categories": [
    {
      "name": "superpowers",
      "skills": [
        { "id": "superpowers:brainstorming", "name": "brainstorming", "description": "..." },
        { "id": "superpowers:writing-plans", "name": "writing-plans", "description": "..." }
      ]
    },
    {
      "name": "everything-claude-code",
      "skills": [
        { "id": "everything-claude-code:tdd", "name": "tdd", "description": "..." }
      ]
    }
  ]
}
```

### 캐싱

- 메모리 캐시, TTL 5분
- 파일시스템 스캔 비용 절감

### 파일

- `backend/app/routers/skills.py` — API 엔드포인트
- `backend/app/services/skill_scanner.py` — 파일시스템 스캔 + frontmatter 파싱

## Frontend: Modal UI

### AgentForm 변경

- 기존 `TagList` (스킬용) 제거
- "스킬 선택" 버튼 + 선택된 스킬 태그 칩 표시로 교체
- 태그 칩에 X 버튼으로 개별 제거 가능

### SkillPickerModal 구조

```
┌─────────────────────────────────┐
│  스킬 선택                    ✕ │
│─────────────────────────────────│
│  🔍 스킬 검색...                │
│─────────────────────────────────│
│  ▼ superpowers (3/12)           │
│    ☑ brainstorming              │
│    ☐ writing-plans              │
│    ☐ executing-plans            │
│    ...                          │
│  ▶ everything-claude-code (0/45)│
│  ▶ ui-ux-pro-max (0/1)         │
│─────────────────────────────────│
│           [확인]  [취소]        │
└─────────────────────────────────┘
```

### 주요 동작

- 카테고리 헤더 클릭으로 아코디언 접기/펼치기
- 카테고리 헤더에 `(선택된 수/전체 수)` 표시
- 검색 시 매칭되는 스킬만 필터 (카테고리 자동 펼침)
- 확인 → 선택 반영, 취소 → 변경 없이 닫힘
- 모달 외부 클릭 → 취소와 동일

### 컴포넌트 구조

- `SkillPickerModal.tsx` — 모달 + 검색 + 카테고리 아코디언
- `SkillCategoryGroup.tsx` — 카테고리 헤더 + 체크박스 목록
- `SkillChips.tsx` — 선택된 스킬 태그 칩 + "스킬 선택" 버튼

## Data Flow

1. 모달 열림 → `GET /api/skills` (React Query, staleTime 5분)
2. `form.skills`로 초기 체크 상태 세팅
3. 모달 내 임시 상태(`selectedSkills`)로 체크/언체크 관리
4. 확인 → `update("skills", selectedSkills)` 호출
5. 취소 → 임시 상태 버림

## 호환성

- `AgentFormData.skills`는 `string[]` 유지
- 스킬 ID: `"카테고리:이름"` 형태
- 백엔드 Agent 모델 변경 없음

## 파일 변경 목록

| 파일 | 변경 |
|------|------|
| `backend/app/routers/skills.py` | 신규 — 스킬 스캔 API |
| `backend/app/services/skill_scanner.py` | 신규 — 파일시스템 스캔 + 파싱 |
| `backend/app/main.py` | skills 라우터 등록 |
| `frontend/src/api/skills.ts` | 신규 — API 클라이언트 |
| `frontend/src/components/agent-builder/SkillPickerModal.tsx` | 신규 |
| `frontend/src/components/agent-builder/SkillCategoryGroup.tsx` | 신규 |
| `frontend/src/components/agent-builder/SkillChips.tsx` | 신규 |
| `frontend/src/components/agent-builder/AgentForm.tsx` | 수정 — TagList → SkillChips |
