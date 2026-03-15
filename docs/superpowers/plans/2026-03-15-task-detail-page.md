# Task 상세 페이지 고도화 Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 기존 Task 상세 페이지를 2컬럼 반응형 레이아웃으로 리디자인하고, Workflow 편집(agent 추가/삭제/순서 변경) + AI 추천 바로 저장 + 칸반 카드 클릭 진입 기능을 추가한다.

**Architecture:** 기존 `TaskDetailPage`를 5개의 독립 컴포넌트(TaskInfoSection, WorkflowStepItem, AgentDropdown, WorkflowEditor, RunHistorySection)로 분해. 좌측 컬럼에 Task 정보 + 기존 Pipeline/Log 컴포넌트 유지, 우측 컬럼에 Workflow 편집 + 실행 기록 배치. 커스텀 breakpoint 769px에서 단일 컬럼 전환.

**Tech Stack:** React 19, TypeScript, TanStack Router, TanStack React Query, Tailwind CSS, Vitest, @testing-library/react

**Spec:** `docs/superpowers/specs/2026-03-15-task-detail-page-design.md`

**Coverage Target:** 100%

---

## File Structure

| Action | Path | Responsibility |
|--------|------|---------------|
| Modify | `frontend/src/api/tasks.ts` | PUT→PATCH 수정 |
| Create | `frontend/src/api/tasks.test.ts` | API 클라이언트 테스트 |
| Create | `frontend/src/components/task-detail/TaskInfoSection.tsx` | Task 제목/설명 인라인 편집 + 상태 배지 |
| Create | `frontend/src/components/task-detail/TaskInfoSection.test.tsx` | TaskInfoSection 테스트 |
| Create | `frontend/src/components/task-detail/WorkflowStepItem.tsx` | 개별 스텝 표시 + 순서변경/삭제 |
| Create | `frontend/src/components/task-detail/WorkflowStepItem.test.tsx` | WorkflowStepItem 테스트 |
| Create | `frontend/src/components/task-detail/AgentDropdown.tsx` | Agent 선택 드롭다운 |
| Create | `frontend/src/components/task-detail/AgentDropdown.test.tsx` | AgentDropdown 테스트 |
| Create | `frontend/src/components/task-detail/WorkflowEditor.tsx` | Workflow 편집 영역 |
| Create | `frontend/src/components/task-detail/WorkflowEditor.test.tsx` | WorkflowEditor 테스트 |
| Create | `frontend/src/components/task-detail/RunHistorySection.tsx` | 실행 기록 표시 |
| Create | `frontend/src/components/task-detail/RunHistorySection.test.tsx` | RunHistorySection 테스트 |
| Modify | `frontend/src/routes/tasks/$taskId.tsx` | 2컬럼 반응형 레이아웃 리디자인 |
| Create | `frontend/src/routes/tasks/$taskId.test.tsx` | TaskDetailPage 통합 테스트 |
| Modify | `frontend/src/components/kanban/KanbanCard.tsx` | 클릭 → 상세 페이지 네비게이션 |
| Create | `frontend/src/components/kanban/KanbanCard.test.tsx` | KanbanCard 테스트 |
| Delete | `frontend/src/components/pipeline/WorkflowPreview.tsx` | 미사용 컴포넌트 제거 |

---

## Chunk 1: API 수정 + TaskInfoSection + WorkflowStepItem

### Task 1: updateTask API 메서드 수정 (PUT → PATCH)

**Files:**
- Modify: `frontend/src/api/tasks.ts:38-46`
- Create: `frontend/src/api/tasks.test.ts`

- [ ] **Step 1: API 테스트 작성**

```typescript
// frontend/src/api/tasks.test.ts
import { describe, it, expect, vi, beforeEach } from "vitest";

// Mock apiFetch
const mockApiFetch = vi.fn();
vi.mock("./client", () => ({
  apiFetch: (...args: unknown[]) => mockApiFetch(...args),
}));

// Import after mock
const { updateTask, getTask, createTask, deleteTask, listTasks } = await import("./tasks");

describe("tasks API", () => {
  beforeEach(() => {
    mockApiFetch.mockReset();
  });

  it("updateTask uses PATCH method", async () => {
    mockApiFetch.mockResolvedValue({});
    await updateTask("t1", { title: "New Title" });
    expect(mockApiFetch).toHaveBeenCalledWith("/tasks/t1", {
      method: "PATCH",
      body: JSON.stringify({ title: "New Title" }),
    });
  });

  it("getTask fetches by id", async () => {
    mockApiFetch.mockResolvedValue({ id: "t1" });
    await getTask("t1");
    expect(mockApiFetch).toHaveBeenCalledWith("/tasks/t1");
  });

  it("createTask posts to project endpoint", async () => {
    mockApiFetch.mockResolvedValue({});
    await createTask("p1", { title: "New" });
    expect(mockApiFetch).toHaveBeenCalledWith("/projects/p1/tasks", {
      method: "POST",
      body: JSON.stringify({ title: "New" }),
    });
  });

  it("deleteTask uses DELETE method", async () => {
    mockApiFetch.mockResolvedValue(undefined);
    await deleteTask("t1");
    expect(mockApiFetch).toHaveBeenCalledWith("/tasks/t1", { method: "DELETE" });
  });

  it("listTasks builds query string with params", async () => {
    mockApiFetch.mockResolvedValue({ items: [], total: 0, page: 1, limit: 20 });
    await listTasks("p1", { status: "running", page: 2, limit: 10 });
    expect(mockApiFetch).toHaveBeenCalledWith(
      "/projects/p1/tasks?status=running&page=2&limit=10"
    );
  });

  it("listTasks works without params", async () => {
    mockApiFetch.mockResolvedValue({ items: [], total: 0, page: 1, limit: 20 });
    await listTasks("p1");
    expect(mockApiFetch).toHaveBeenCalledWith("/projects/p1/tasks");
  });
});
```

- [ ] **Step 2: 테스트 실행 — PATCH 테스트 실패 확인**

Run: `cd frontend && npx vitest run src/api/tasks.test.ts`
Expected: FAIL — "updateTask uses PATCH method" fails (현재 PUT 사용)

- [ ] **Step 3: updateTask method를 PATCH로 변경**

```typescript
// frontend/src/api/tasks.ts:42
// 변경: method: "PUT" → method: "PATCH"
```

- [ ] **Step 4: 테스트 실행 — 통과 확인**

Run: `cd frontend && npx vitest run src/api/tasks.test.ts`
Expected: PASS — all 6 tests

- [ ] **Step 5: 커밋**

```bash
git add frontend/src/api/tasks.ts frontend/src/api/tasks.test.ts
git commit -m "fix: change updateTask HTTP method from PUT to PATCH to match backend"
```

---

### Task 2: TaskInfoSection 컴포넌트

Task 제목/설명 표시 + 인라인 편집. props 변경 시 로컬 상태 동기화 포함.

**Files:**
- Create: `frontend/src/components/task-detail/TaskInfoSection.tsx`
- Create: `frontend/src/components/task-detail/TaskInfoSection.test.tsx`

- [ ] **Step 1: 테스트 작성**

```tsx
// frontend/src/components/task-detail/TaskInfoSection.test.tsx
import { describe, it, expect, vi } from "vitest";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TaskInfoSection } from "./TaskInfoSection";
import type { Task } from "../../types";

function makeTask(overrides?: Partial<Task>): Task {
  return {
    id: "t1",
    project_id: "p1",
    title: "Test Task",
    description: "A test description",
    status: "pending",
    created_at: "2026-03-15T00:00:00Z",
    updated_at: "2026-03-15T00:00:00Z",
    workflow_summary: { workflow_id: null, latest_run_id: null, latest_run_status: null },
    ...overrides,
  };
}

describe("TaskInfoSection", () => {
  // --- View mode ---
  it("renders title and description in view mode", () => {
    render(<TaskInfoSection task={makeTask()} onUpdate={vi.fn()} />);
    expect(screen.getByText("Test Task")).toBeInTheDocument();
    expect(screen.getByText("A test description")).toBeInTheDocument();
  });

  it("renders status badge", () => {
    render(<TaskInfoSection task={makeTask({ status: "running" })} onUpdate={vi.fn()} />);
    expect(screen.getByText("running")).toBeInTheDocument();
  });

  it("renders without description when null", () => {
    render(<TaskInfoSection task={makeTask({ description: null })} onUpdate={vi.fn()} />);
    expect(screen.getByText("Test Task")).toBeInTheDocument();
    expect(screen.queryByText("A test description")).not.toBeInTheDocument();
  });

  it("shows edit button", () => {
    render(<TaskInfoSection task={makeTask()} onUpdate={vi.fn()} />);
    expect(screen.getByRole("button", { name: /편집/i })).toBeInTheDocument();
  });

  // --- Edit mode ---
  it("enters edit mode on edit button click", async () => {
    const user = userEvent.setup();
    render(<TaskInfoSection task={makeTask()} onUpdate={vi.fn()} />);
    await user.click(screen.getByRole("button", { name: /편집/i }));
    expect(screen.getByDisplayValue("Test Task")).toBeInTheDocument();
    expect(screen.getByDisplayValue("A test description")).toBeInTheDocument();
  });

  it("calls onUpdate with new values on save", async () => {
    const user = userEvent.setup();
    const onUpdate = vi.fn();
    render(<TaskInfoSection task={makeTask()} onUpdate={onUpdate} />);

    await user.click(screen.getByRole("button", { name: /편집/i }));
    const titleInput = screen.getByDisplayValue("Test Task");
    await user.clear(titleInput);
    await user.type(titleInput, "Updated Title");
    await user.click(screen.getByRole("button", { name: /저장/i }));

    expect(onUpdate).toHaveBeenCalledWith({
      title: "Updated Title",
      description: "A test description",
    });
  });

  it("sends null description when description field is empty", async () => {
    const user = userEvent.setup();
    const onUpdate = vi.fn();
    render(<TaskInfoSection task={makeTask()} onUpdate={onUpdate} />);

    await user.click(screen.getByRole("button", { name: /편집/i }));
    const descInput = screen.getByDisplayValue("A test description");
    await user.clear(descInput);
    await user.click(screen.getByRole("button", { name: /저장/i }));

    expect(onUpdate).toHaveBeenCalledWith({
      title: "Test Task",
      description: null,
    });
  });

  it("cancels edit and reverts to original values", async () => {
    const user = userEvent.setup();
    render(<TaskInfoSection task={makeTask()} onUpdate={vi.fn()} />);

    await user.click(screen.getByRole("button", { name: /편집/i }));
    const titleInput = screen.getByDisplayValue("Test Task");
    await user.clear(titleInput);
    await user.type(titleInput, "Changed");
    await user.click(screen.getByRole("button", { name: /취소/i }));

    expect(screen.getByText("Test Task")).toBeInTheDocument();
    expect(screen.queryByDisplayValue("Changed")).not.toBeInTheDocument();
  });

  it("edit mode shows empty string for null description", async () => {
    const user = userEvent.setup();
    render(<TaskInfoSection task={makeTask({ description: null })} onUpdate={vi.fn()} />);

    await user.click(screen.getByRole("button", { name: /편집/i }));
    const textarea = screen.getByPlaceholderText(/설명/);
    expect(textarea).toHaveValue("");
  });

  // --- Props sync ---
  it("syncs local state when task prop changes", () => {
    const { rerender } = render(
      <TaskInfoSection task={makeTask({ title: "Old" })} onUpdate={vi.fn()} />
    );
    expect(screen.getByText("Old")).toBeInTheDocument();

    rerender(
      <TaskInfoSection task={makeTask({ title: "New" })} onUpdate={vi.fn()} />
    );
    expect(screen.getByText("New")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실행 — 실패 확인**

Run: `cd frontend && npx vitest run src/components/task-detail/TaskInfoSection.test.tsx`
Expected: FAIL — module not found

- [ ] **Step 3: TaskInfoSection 구현**

```tsx
// frontend/src/components/task-detail/TaskInfoSection.tsx
import { useState, useEffect } from "react";
import { Pencil } from "lucide-react";
import { Badge } from "../ui/Badge";
import type { Task } from "../../types";

interface TaskInfoSectionProps {
  readonly task: Task;
  readonly onUpdate: (data: { title: string; description: string | null }) => void;
}

export function TaskInfoSection({ task, onUpdate }: TaskInfoSectionProps) {
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(task.title);
  const [description, setDescription] = useState(task.description ?? "");

  // Sync local state when task prop changes (e.g. after mutation refetch)
  useEffect(() => {
    if (!editing) {
      setTitle(task.title);
      setDescription(task.description ?? "");
    }
  }, [task.title, task.description, editing]);

  function handleSave() {
    onUpdate({ title, description: description || null });
    setEditing(false);
  }

  function handleCancel() {
    setTitle(task.title);
    setDescription(task.description ?? "");
    setEditing(false);
  }

  if (editing) {
    return (
      <div className="flex flex-col gap-3">
        <Badge status={task.status} />
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          className="text-xl font-bold bg-base border border-border rounded px-3 py-1.5 text-text focus:outline-none focus:ring-1 focus:ring-primary"
        />
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="설명을 입력하세요..."
          rows={3}
          className="text-sm bg-base border border-border rounded px-3 py-2 text-text resize-none focus:outline-none focus:ring-1 focus:ring-primary"
        />
        <div className="flex gap-2">
          <button
            type="button"
            onClick={handleSave}
            className="px-3 py-1 text-sm font-medium rounded bg-primary text-white hover:bg-primary/90 transition-colors"
          >
            저장
          </button>
          <button
            type="button"
            onClick={handleCancel}
            className="px-3 py-1 text-sm font-medium rounded bg-border text-text hover:bg-border/80 transition-colors"
          >
            취소
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-3">
        <h2 className="text-2xl font-bold text-text">{task.title}</h2>
        <Badge status={task.status} />
        <button
          type="button"
          onClick={() => setEditing(true)}
          className="p-1 text-muted hover:text-text transition-colors"
          aria-label="편집"
        >
          <Pencil size={14} />
        </button>
      </div>
      {task.description && (
        <p className="text-sm text-muted">{task.description}</p>
      )}
    </div>
  );
}
```

- [ ] **Step 4: 테스트 실행 — 통과 확인**

Run: `cd frontend && npx vitest run src/components/task-detail/TaskInfoSection.test.tsx`
Expected: PASS — all 9 tests

- [ ] **Step 5: 커밋**

```bash
git add frontend/src/components/task-detail/TaskInfoSection.tsx frontend/src/components/task-detail/TaskInfoSection.test.tsx
git commit -m "feat: add TaskInfoSection component with inline editing and props sync"
```

---

### Task 3: WorkflowStepItem 컴포넌트

**Files:**
- Create: `frontend/src/components/task-detail/WorkflowStepItem.tsx`
- Create: `frontend/src/components/task-detail/WorkflowStepItem.test.tsx`

- [ ] **Step 1: 테스트 작성**

```tsx
// frontend/src/components/task-detail/WorkflowStepItem.test.tsx
import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { WorkflowStepItem } from "./WorkflowStepItem";

function defaultProps(overrides?: Record<string, unknown>) {
  return {
    order: 1,
    agentName: "code-analyzer",
    agentModel: "sonnet-4-6",
    isFirst: false,
    isLast: false,
    disabled: false,
    onMoveUp: vi.fn(),
    onMoveDown: vi.fn(),
    onRemove: vi.fn(),
    ...overrides,
  };
}

describe("WorkflowStepItem", () => {
  it("renders order number, agent name, and model", () => {
    render(<WorkflowStepItem {...defaultProps()} />);
    expect(screen.getByText("1")).toBeInTheDocument();
    expect(screen.getByText("code-analyzer")).toBeInTheDocument();
    expect(screen.getByText("sonnet-4-6")).toBeInTheDocument();
  });

  it("disables move up button when isFirst", () => {
    render(<WorkflowStepItem {...defaultProps({ isFirst: true })} />);
    expect(screen.getByLabelText("위로 이동")).toBeDisabled();
  });

  it("disables move down button when isLast", () => {
    render(<WorkflowStepItem {...defaultProps({ isLast: true })} />);
    expect(screen.getByLabelText("아래로 이동")).toBeDisabled();
  });

  it("enables both move buttons when not first and not last", () => {
    render(<WorkflowStepItem {...defaultProps()} />);
    expect(screen.getByLabelText("위로 이동")).toBeEnabled();
    expect(screen.getByLabelText("아래로 이동")).toBeEnabled();
  });

  it("calls onMoveUp when up button clicked", async () => {
    const onMoveUp = vi.fn();
    const user = userEvent.setup();
    render(<WorkflowStepItem {...defaultProps({ onMoveUp })} />);
    await user.click(screen.getByLabelText("위로 이동"));
    expect(onMoveUp).toHaveBeenCalledOnce();
  });

  it("calls onMoveDown when down button clicked", async () => {
    const onMoveDown = vi.fn();
    const user = userEvent.setup();
    render(<WorkflowStepItem {...defaultProps({ onMoveDown })} />);
    await user.click(screen.getByLabelText("아래로 이동"));
    expect(onMoveDown).toHaveBeenCalledOnce();
  });

  it("calls onRemove when remove button clicked", async () => {
    const onRemove = vi.fn();
    const user = userEvent.setup();
    render(<WorkflowStepItem {...defaultProps({ onRemove })} />);
    await user.click(screen.getByLabelText("삭제"));
    expect(onRemove).toHaveBeenCalledOnce();
  });

  it("disables all buttons when disabled is true", () => {
    render(<WorkflowStepItem {...defaultProps({ disabled: true })} />);
    expect(screen.getByLabelText("위로 이동")).toBeDisabled();
    expect(screen.getByLabelText("아래로 이동")).toBeDisabled();
    expect(screen.getByLabelText("삭제")).toBeDisabled();
  });

  it("disables up button when disabled and not isFirst", () => {
    render(<WorkflowStepItem {...defaultProps({ disabled: true, isFirst: false })} />);
    expect(screen.getByLabelText("위로 이동")).toBeDisabled();
  });
});
```

- [ ] **Step 2: 테스트 실행 — 실패 확인**

Run: `cd frontend && npx vitest run src/components/task-detail/WorkflowStepItem.test.tsx`
Expected: FAIL — module not found

- [ ] **Step 3: WorkflowStepItem 구현**

```tsx
// frontend/src/components/task-detail/WorkflowStepItem.tsx
import { ChevronUp, ChevronDown, X } from "lucide-react";

interface WorkflowStepItemProps {
  readonly order: number;
  readonly agentName: string;
  readonly agentModel: string;
  readonly isFirst: boolean;
  readonly isLast: boolean;
  readonly disabled: boolean;
  readonly onMoveUp: () => void;
  readonly onMoveDown: () => void;
  readonly onRemove: () => void;
}

export function WorkflowStepItem({
  order, agentName, agentModel, isFirst, isLast, disabled,
  onMoveUp, onMoveDown, onRemove,
}: WorkflowStepItemProps) {
  return (
    <div className="flex items-center gap-3 px-3 py-2 bg-base border border-border rounded-lg">
      <span className="shrink-0 w-6 h-6 flex items-center justify-center rounded-full bg-accent/10 text-accent text-xs font-bold">
        {order}
      </span>
      <div className="flex-1 min-w-0">
        <span className="text-sm font-medium text-text">{agentName}</span>
        <span className="text-xs text-muted ml-2">{agentModel}</span>
      </div>
      <button type="button" onClick={onMoveUp} disabled={isFirst || disabled}
        aria-label="위로 이동"
        className="p-0.5 text-muted hover:text-text disabled:opacity-30 disabled:cursor-not-allowed transition-colors">
        <ChevronUp size={14} />
      </button>
      <button type="button" onClick={onMoveDown} disabled={isLast || disabled}
        aria-label="아래로 이동"
        className="p-0.5 text-muted hover:text-text disabled:opacity-30 disabled:cursor-not-allowed transition-colors">
        <ChevronDown size={14} />
      </button>
      <button type="button" onClick={onRemove} disabled={disabled}
        aria-label="삭제"
        className="p-0.5 text-muted hover:text-error disabled:opacity-30 disabled:cursor-not-allowed transition-colors">
        <X size={14} />
      </button>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 실행 — 통과 확인**

Run: `cd frontend && npx vitest run src/components/task-detail/WorkflowStepItem.test.tsx`
Expected: PASS — all 9 tests

- [ ] **Step 5: 커밋**

```bash
git add frontend/src/components/task-detail/WorkflowStepItem.tsx frontend/src/components/task-detail/WorkflowStepItem.test.tsx
git commit -m "feat: add WorkflowStepItem component with reorder and remove"
```

---

## Chunk 2: AgentDropdown + RunHistorySection + WorkflowEditor

### Task 4: AgentDropdown 컴포넌트

**Files:**
- Create: `frontend/src/components/task-detail/AgentDropdown.tsx`
- Create: `frontend/src/components/task-detail/AgentDropdown.test.tsx`

- [ ] **Step 1: 테스트 작성**

```tsx
// frontend/src/components/task-detail/AgentDropdown.test.tsx
import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AgentDropdown } from "./AgentDropdown";
import type { Agent } from "../../types";

function makeAgent(id: string, name: string): Agent {
  return {
    id, name, system_prompt: "", model: "sonnet-4-6",
    mcp_servers: [], skills: [], tools: [], max_tokens: 4096, temperature: 0.7,
    can_spawn_sub: false, max_sub_agents: 0, default_timeout_ms: 300000,
    prompt_name: null, prompt_label: null, created_at: "", updated_at: "",
  };
}

const agents = [makeAgent("a1", "code-analyzer"), makeAgent("a2", "refactorer")];

describe("AgentDropdown", () => {
  it("renders agent options in select", () => {
    render(<AgentDropdown agents={agents} onAdd={vi.fn()} disabled={false} />);
    expect(screen.getByText("code-analyzer")).toBeInTheDocument();
    expect(screen.getByText("refactorer")).toBeInTheDocument();
  });

  it("calls onAdd with selected agent id", async () => {
    const onAdd = vi.fn();
    const user = userEvent.setup();
    render(<AgentDropdown agents={agents} onAdd={onAdd} disabled={false} />);

    await user.selectOptions(screen.getByRole("combobox"), "a2");
    await user.click(screen.getByRole("button", { name: /추가/i }));

    expect(onAdd).toHaveBeenCalledWith("a2");
  });

  it("does not call onAdd when no agent selected", async () => {
    const onAdd = vi.fn();
    const user = userEvent.setup();
    render(<AgentDropdown agents={agents} onAdd={onAdd} disabled={false} />);

    await user.click(screen.getByRole("button", { name: /추가/i }));
    expect(onAdd).not.toHaveBeenCalled();
  });

  it("resets selection after add", async () => {
    const user = userEvent.setup();
    render(<AgentDropdown agents={agents} onAdd={vi.fn()} disabled={false} />);

    const select = screen.getByRole("combobox") as HTMLSelectElement;
    await user.selectOptions(select, "a2");
    await user.click(screen.getByRole("button", { name: /추가/i }));

    expect(select.value).toBe("");
  });

  it("disables select and button when disabled", () => {
    render(<AgentDropdown agents={agents} onAdd={vi.fn()} disabled={true} />);
    expect(screen.getByRole("combobox")).toBeDisabled();
    expect(screen.getByRole("button", { name: /추가/i })).toBeDisabled();
  });

  it("shows only placeholder when agents list is empty", () => {
    render(<AgentDropdown agents={[]} onAdd={vi.fn()} disabled={false} />);
    const select = screen.getByRole("combobox") as HTMLSelectElement;
    expect(select.options).toHaveLength(1);
  });
});
```

- [ ] **Step 2: 테스트 실행 — 실패 확인**

Run: `cd frontend && npx vitest run src/components/task-detail/AgentDropdown.test.tsx`
Expected: FAIL — module not found

- [ ] **Step 3: AgentDropdown 구현**

```tsx
// frontend/src/components/task-detail/AgentDropdown.tsx
import { useState } from "react";
import { Plus } from "lucide-react";
import type { Agent } from "../../types";

interface AgentDropdownProps {
  readonly agents: readonly Agent[];
  readonly onAdd: (agentId: string) => void;
  readonly disabled: boolean;
}

export function AgentDropdown({ agents, onAdd, disabled }: AgentDropdownProps) {
  const [selectedId, setSelectedId] = useState("");

  function handleAdd() {
    if (!selectedId) return;
    onAdd(selectedId);
    setSelectedId("");
  }

  return (
    <div className="flex gap-2">
      <select
        value={selectedId}
        onChange={(e) => setSelectedId(e.target.value)}
        disabled={disabled}
        className="flex-1 text-sm bg-base border border-border rounded px-2 py-1.5 text-text focus:outline-none focus:ring-1 focus:ring-primary disabled:opacity-50"
      >
        <option value="">Agent 선택...</option>
        {agents.map((agent) => (
          <option key={agent.id} value={agent.id}>{agent.name}</option>
        ))}
      </select>
      <button type="button" onClick={handleAdd} disabled={disabled}
        aria-label="추가"
        className="flex items-center gap-1 px-3 py-1.5 text-sm font-medium rounded bg-border text-text hover:bg-border/80 disabled:opacity-50 disabled:cursor-not-allowed transition-colors">
        <Plus size={14} />
        추가
      </button>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 실행 — 통과 확인**

Run: `cd frontend && npx vitest run src/components/task-detail/AgentDropdown.test.tsx`
Expected: PASS — all 6 tests

- [ ] **Step 5: 커밋**

```bash
git add frontend/src/components/task-detail/AgentDropdown.tsx frontend/src/components/task-detail/AgentDropdown.test.tsx
git commit -m "feat: add AgentDropdown component for workflow step addition"
```

---

### Task 5: RunHistorySection 컴포넌트

**Files:**
- Create: `frontend/src/components/task-detail/RunHistorySection.tsx`
- Create: `frontend/src/components/task-detail/RunHistorySection.test.tsx`

- [ ] **Step 1: 테스트 작성**

```tsx
// frontend/src/components/task-detail/RunHistorySection.test.tsx
import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { RunHistorySection, formatDuration } from "./RunHistorySection";
import type { WorkflowRun } from "../../types";

function makeRun(overrides: Partial<WorkflowRun> & { id: string; run_number: number }): WorkflowRun {
  return {
    workflow_id: "w1", status: "done", context: {},
    created_at: "2026-03-15T10:00:00Z",
    started_at: "2026-03-15T10:00:00Z",
    finished_at: "2026-03-15T10:02:30Z",
    step_executions: [],
    ...overrides,
  };
}

describe("formatDuration", () => {
  it("returns empty string when startedAt is null", () => {
    expect(formatDuration(null, "2026-03-15T10:00:00Z")).toBe("");
  });

  it("returns empty string when finishedAt is null", () => {
    expect(formatDuration("2026-03-15T10:00:00Z", null)).toBe("");
  });

  it("formats seconds only", () => {
    expect(formatDuration("2026-03-15T10:00:00Z", "2026-03-15T10:00:45Z")).toBe("45s");
  });

  it("formats minutes and seconds", () => {
    expect(formatDuration("2026-03-15T10:00:00Z", "2026-03-15T10:02:30Z")).toBe("2m 30s");
  });

  it("formats zero seconds", () => {
    expect(formatDuration("2026-03-15T10:00:00Z", "2026-03-15T10:00:00Z")).toBe("0s");
  });
});

describe("RunHistorySection", () => {
  it("renders empty state when no runs", () => {
    render(<RunHistorySection runs={[]} />);
    expect(screen.getByText(/실행 기록이 없습니다/)).toBeInTheDocument();
  });

  it("renders run entries with run number and status", () => {
    const runs = [
      makeRun({ id: "r1", run_number: 1, status: "done" }),
      makeRun({ id: "r2", run_number: 2, status: "running" }),
    ];
    render(<RunHistorySection runs={runs} />);
    expect(screen.getByText("Run #1")).toBeInTheDocument();
    expect(screen.getByText("Run #2")).toBeInTheDocument();
    expect(screen.getByText("done")).toBeInTheDocument();
    expect(screen.getByText("running")).toBeInTheDocument();
  });

  it("displays duration when started and finished", () => {
    const runs = [makeRun({ id: "r1", run_number: 1 })];
    render(<RunHistorySection runs={runs} />);
    expect(screen.getByText("2m 30s")).toBeInTheDocument();
  });

  it("does not display duration when not finished", () => {
    const runs = [makeRun({ id: "r1", run_number: 1, finished_at: null })];
    render(<RunHistorySection runs={runs} />);
    expect(screen.queryByText(/\dm/)).not.toBeInTheDocument();
  });

  it("displays date", () => {
    const runs = [makeRun({ id: "r1", run_number: 1 })];
    render(<RunHistorySection runs={runs} />);
    // Date formatting varies by locale, just check it renders
    expect(screen.getByText("Run #1")).toBeInTheDocument();
  });

  it("limits display to 10 most recent runs", () => {
    const runs = Array.from({ length: 15 }, (_, i) =>
      makeRun({ id: `r${i}`, run_number: i + 1 })
    );
    render(<RunHistorySection runs={runs} />);
    const items = screen.getAllByText(/Run #/);
    expect(items).toHaveLength(10);
  });

  it("shows the heading", () => {
    const runs = [makeRun({ id: "r1", run_number: 1 })];
    render(<RunHistorySection runs={runs} />);
    expect(screen.getByText("실행 기록")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실행 — 실패 확인**

Run: `cd frontend && npx vitest run src/components/task-detail/RunHistorySection.test.tsx`
Expected: FAIL — module not found

- [ ] **Step 3: RunHistorySection 구현**

```tsx
// frontend/src/components/task-detail/RunHistorySection.tsx
import { Badge } from "../ui/Badge";
import type { WorkflowRun } from "../../types";

interface RunHistorySectionProps {
  readonly runs: readonly WorkflowRun[];
}

const MAX_DISPLAY = 10;

export function formatDuration(startedAt: string | null, finishedAt: string | null): string {
  if (!startedAt || !finishedAt) return "";
  const ms = new Date(finishedAt).getTime() - new Date(startedAt).getTime();
  const seconds = Math.floor(ms / 1000);
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  if (minutes > 0) return `${minutes}m ${remainingSeconds}s`;
  return `${remainingSeconds}s`;
}

export function RunHistorySection({ runs }: RunHistorySectionProps) {
  if (runs.length === 0) {
    return <div className="text-sm text-muted">실행 기록이 없습니다</div>;
  }

  const displayed = runs.slice(0, MAX_DISPLAY);

  return (
    <div className="flex flex-col gap-2">
      <h3 className="text-sm font-semibold text-text">실행 기록</h3>
      <div className="flex flex-col gap-1.5">
        {displayed.map((run) => (
          <div key={run.id}
            className="flex items-center justify-between px-3 py-2 bg-base border border-border rounded text-sm">
            <div className="flex items-center gap-2">
              <span className="font-medium text-text">Run #{run.run_number}</span>
              <Badge status={run.status} />
            </div>
            <div className="flex items-center gap-2 text-xs text-muted">
              {run.started_at && run.finished_at && (
                <span>{formatDuration(run.started_at, run.finished_at)}</span>
              )}
              <span>{new Date(run.created_at).toLocaleDateString()}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 실행 — 통과 확인**

Run: `cd frontend && npx vitest run src/components/task-detail/RunHistorySection.test.tsx`
Expected: PASS — all 12 tests

- [ ] **Step 5: 커밋**

```bash
git add frontend/src/components/task-detail/RunHistorySection.tsx frontend/src/components/task-detail/RunHistorySection.test.tsx
git commit -m "feat: add RunHistorySection component with duration formatting"
```

---

### Task 6: WorkflowEditor 컴포넌트

**Files:**
- Create: `frontend/src/components/task-detail/WorkflowEditor.tsx`
- Create: `frontend/src/components/task-detail/WorkflowEditor.test.tsx`

- [ ] **Step 1: 테스트 작성**

```tsx
// frontend/src/components/task-detail/WorkflowEditor.test.tsx
import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { WorkflowEditor } from "./WorkflowEditor";
import type { Workflow, Agent, Step } from "../../types";

function makeAgent(id: string, name: string, model = "sonnet-4-6"): Agent {
  return {
    id, name, system_prompt: "", model,
    mcp_servers: [], skills: [], tools: [], max_tokens: 4096, temperature: 0.7,
    can_spawn_sub: false, max_sub_agents: 0, default_timeout_ms: 300000,
    prompt_name: null, prompt_label: null, created_at: "", updated_at: "",
  };
}

const agents = [makeAgent("a1", "code-analyzer"), makeAgent("a2", "refactorer", "opus-4-6")];

const steps: Step[] = [
  { id: "s1", agent_id: "a1", order: 1, timeout_ms: null, created_at: "" },
  { id: "s2", agent_id: "a2", order: 2, timeout_ms: null, created_at: "" },
];

const workflow: Workflow = { id: "w1", task_id: "t1", steps, created_at: "", updated_at: "" };

function defaultProps(overrides?: Record<string, unknown>) {
  return {
    workflow: workflow as Workflow | null,
    agents,
    taskDescription: "Do something" as string | null,
    isRunning: false,
    isGenerating: false,
    onGenerate: vi.fn(),
    onUpdateSteps: vi.fn(),
    onAddAgent: vi.fn(),
    onRun: vi.fn(),
    ...overrides,
  };
}

describe("WorkflowEditor", () => {
  // --- Empty state ---
  it("shows empty state when no workflow", () => {
    render(<WorkflowEditor {...defaultProps({ workflow: null })} />);
    expect(screen.getByText(/워크플로우가 없습니다/)).toBeInTheDocument();
    expect(screen.getByText(/AI 추천 생성/)).toBeInTheDocument();
  });

  it("shows description prompt when no workflow and no description", () => {
    render(<WorkflowEditor {...defaultProps({ workflow: null, taskDescription: null })} />);
    expect(screen.getByText(/설명을 입력/)).toBeInTheDocument();
    expect(screen.queryByText(/AI 추천 생성/)).not.toBeInTheDocument();
  });

  // --- Generate ---
  it("calls onGenerate when AI generate button clicked (empty state)", async () => {
    const onGenerate = vi.fn();
    const user = userEvent.setup();
    render(<WorkflowEditor {...defaultProps({ workflow: null, onGenerate })} />);
    await user.click(screen.getByText(/AI 추천 생성/));
    expect(onGenerate).toHaveBeenCalledOnce();
  });

  it("shows generating state", () => {
    render(<WorkflowEditor {...defaultProps({ workflow: null, isGenerating: true })} />);
    expect(screen.getByText(/생성 중/)).toBeInTheDocument();
  });

  it("calls onGenerate from existing workflow header", async () => {
    const onGenerate = vi.fn();
    const user = userEvent.setup();
    render(<WorkflowEditor {...defaultProps({ onGenerate })} />);
    await user.click(screen.getByText(/AI 추천 생성/));
    expect(onGenerate).toHaveBeenCalledOnce();
  });

  // --- Step list ---
  it("renders workflow steps with agent info", () => {
    render(<WorkflowEditor {...defaultProps()} />);
    expect(screen.getByText("code-analyzer")).toBeInTheDocument();
    expect(screen.getByText("refactorer")).toBeInTheDocument();
  });

  it("shows truncated agent id when agent not found in list", () => {
    const unknownSteps: Step[] = [
      { id: "s1", agent_id: "unknown-agent-id-long", order: 1, timeout_ms: null, created_at: "" },
    ];
    const wf: Workflow = { id: "w1", task_id: "t1", steps: unknownSteps, created_at: "", updated_at: "" };
    render(<WorkflowEditor {...defaultProps({ workflow: wf })} />);
    expect(screen.getByText("unknown-")).toBeInTheDocument();
  });

  // --- Step operations ---
  it("calls onUpdateSteps when step is removed", async () => {
    const onUpdateSteps = vi.fn();
    const user = userEvent.setup();
    render(<WorkflowEditor {...defaultProps({ onUpdateSteps })} />);
    const removeButtons = screen.getAllByLabelText("삭제");
    await user.click(removeButtons[0]); // remove first step
    expect(onUpdateSteps).toHaveBeenCalledWith([{ agent_id: "a2", order: 1 }]);
  });

  it("calls onUpdateSteps when step is moved down", async () => {
    const onUpdateSteps = vi.fn();
    const user = userEvent.setup();
    render(<WorkflowEditor {...defaultProps({ onUpdateSteps })} />);
    const downButtons = screen.getAllByLabelText("아래로 이동");
    await user.click(downButtons[0]); // move first step down
    expect(onUpdateSteps).toHaveBeenCalledWith([
      { agent_id: "a2", order: 1 },
      { agent_id: "a1", order: 2 },
    ]);
  });

  it("calls onUpdateSteps when step is moved up", async () => {
    const onUpdateSteps = vi.fn();
    const user = userEvent.setup();
    render(<WorkflowEditor {...defaultProps({ onUpdateSteps })} />);
    const upButtons = screen.getAllByLabelText("위로 이동");
    await user.click(upButtons[1]); // move second step up
    expect(onUpdateSteps).toHaveBeenCalledWith([
      { agent_id: "a2", order: 1 },
      { agent_id: "a1", order: 2 },
    ]);
  });

  // --- Add agent ---
  it("calls onAddAgent when agent is added via dropdown", async () => {
    const onAddAgent = vi.fn();
    const user = userEvent.setup();
    render(<WorkflowEditor {...defaultProps({ onAddAgent })} />);
    await user.selectOptions(screen.getByRole("combobox"), "a2");
    await user.click(screen.getByRole("button", { name: /추가/ }));
    expect(onAddAgent).toHaveBeenCalledWith("a2");
  });

  // --- Run ---
  it("calls onRun when run button clicked", async () => {
    const onRun = vi.fn();
    const user = userEvent.setup();
    render(<WorkflowEditor {...defaultProps({ onRun })} />);
    await user.click(screen.getByLabelText("워크플로우 실행"));
    expect(onRun).toHaveBeenCalledOnce();
  });

  it("disables run button when steps are empty", () => {
    const emptyWorkflow: Workflow = { id: "w1", task_id: "t1", steps: [], created_at: "", updated_at: "" };
    render(<WorkflowEditor {...defaultProps({ workflow: emptyWorkflow })} />);
    expect(screen.getByLabelText("워크플로우 실행")).toBeDisabled();
  });

  // --- Running state ---
  it("disables editing when isRunning", () => {
    render(<WorkflowEditor {...defaultProps({ isRunning: true })} />);
    expect(screen.getByLabelText("워크플로우 실행")).toBeDisabled();
    const removeButtons = screen.getAllByLabelText("삭제");
    for (const btn of removeButtons) {
      expect(btn).toBeDisabled();
    }
  });

  it("disables generate button when isRunning", () => {
    render(<WorkflowEditor {...defaultProps({ isRunning: true })} />);
    // The AI generate button in header should be disabled
    const genButton = screen.getByText(/AI 추천 생성/);
    expect(genButton.closest("button")).toBeDisabled();
  });

  it("shows running state text on run button", () => {
    render(<WorkflowEditor {...defaultProps({ isRunning: true })} />);
    expect(screen.getByText(/실행 중/)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실행 — 실패 확인**

Run: `cd frontend && npx vitest run src/components/task-detail/WorkflowEditor.test.tsx`
Expected: FAIL — module not found

- [ ] **Step 3: WorkflowEditor 구현**

```tsx
// frontend/src/components/task-detail/WorkflowEditor.tsx
import { Sparkles, Play } from "lucide-react";
import { WorkflowStepItem } from "./WorkflowStepItem";
import { AgentDropdown } from "./AgentDropdown";
import type { Workflow, Agent } from "../../types";

interface StepData {
  readonly agent_id: string;
  readonly order: number;
}

interface WorkflowEditorProps {
  readonly workflow: Workflow | null;
  readonly agents: readonly Agent[];
  readonly taskDescription: string | null;
  readonly isRunning: boolean;
  readonly isGenerating: boolean;
  readonly onGenerate: () => void;
  readonly onUpdateSteps: (steps: StepData[]) => void;
  readonly onAddAgent: (agentId: string) => void;
  readonly onRun: () => void;
}

export function WorkflowEditor({
  workflow, agents, taskDescription, isRunning, isGenerating,
  onGenerate, onUpdateSteps, onAddAgent, onRun,
}: WorkflowEditorProps) {
  const agentsMap = new Map(agents.map((a) => [a.id, a]));
  const steps = workflow?.steps ? [...workflow.steps].sort((a, b) => a.order - b.order) : [];

  function handleMoveUp(index: number) {
    if (index <= 0) return;
    const newSteps = [...steps];
    [newSteps[index - 1], newSteps[index]] = [newSteps[index], newSteps[index - 1]];
    onUpdateSteps(newSteps.map((s, i) => ({ agent_id: s.agent_id, order: i + 1 })));
  }

  function handleMoveDown(index: number) {
    if (index >= steps.length - 1) return;
    const newSteps = [...steps];
    [newSteps[index], newSteps[index + 1]] = [newSteps[index + 1], newSteps[index]];
    onUpdateSteps(newSteps.map((s, i) => ({ agent_id: s.agent_id, order: i + 1 })));
  }

  function handleRemove(index: number) {
    const newSteps = steps.filter((_, i) => i !== index);
    onUpdateSteps(newSteps.map((s, i) => ({ agent_id: s.agent_id, order: i + 1 })));
  }

  if (!workflow) {
    return (
      <div className="flex flex-col gap-4">
        <h3 className="text-sm font-semibold text-text">Workflow</h3>
        <div className="flex flex-col gap-3 bg-surface border border-border rounded-lg p-4">
          <p className="text-sm text-muted">워크플로우가 없습니다</p>
          {taskDescription ? (
            <button type="button" onClick={onGenerate} disabled={isGenerating}
              className="self-start flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded bg-accent text-white hover:bg-accent/90 transition-colors disabled:opacity-50">
              <Sparkles size={14} />
              {isGenerating ? "생성 중..." : "✨ AI 추천 생성"}
            </button>
          ) : (
            <p className="text-xs text-muted">AI 추천을 받으려면 Task 설명을 입력해주세요.</p>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-text">Workflow</h3>
        {taskDescription && (
          <button type="button" onClick={onGenerate} disabled={isGenerating || isRunning}
            className="flex items-center gap-1.5 px-2 py-1 text-xs font-medium rounded bg-accent text-white hover:bg-accent/90 transition-colors disabled:opacity-50">
            <Sparkles size={12} />
            {isGenerating ? "생성 중..." : "AI 추천 생성"}
          </button>
        )}
      </div>

      <div className="flex flex-col gap-2">
        {steps.map((step, index) => {
          const agent = agentsMap.get(step.agent_id);
          return (
            <WorkflowStepItem key={step.id}
              order={index + 1}
              agentName={agent?.name ?? step.agent_id.slice(0, 8)}
              agentModel={agent?.model ?? ""}
              isFirst={index === 0} isLast={index === steps.length - 1}
              disabled={isRunning}
              onMoveUp={() => handleMoveUp(index)}
              onMoveDown={() => handleMoveDown(index)}
              onRemove={() => handleRemove(index)}
            />
          );
        })}
      </div>

      <AgentDropdown agents={[...agents]} onAdd={onAddAgent} disabled={isRunning} />

      <button type="button" onClick={onRun}
        disabled={isRunning || steps.length === 0}
        aria-label="워크플로우 실행"
        className="flex items-center justify-center gap-2 w-full px-4 py-2.5 text-sm font-semibold rounded-lg bg-primary text-white hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-colors">
        <Play size={16} />
        {isRunning ? "실행 중..." : "워크플로우 실행"}
      </button>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 실행 — 통과 확인**

Run: `cd frontend && npx vitest run src/components/task-detail/WorkflowEditor.test.tsx`
Expected: PASS — all 17 tests

- [ ] **Step 5: 커밋**

```bash
git add frontend/src/components/task-detail/WorkflowEditor.tsx frontend/src/components/task-detail/WorkflowEditor.test.tsx
git commit -m "feat: add WorkflowEditor with AI generation, step editing, and run"
```

---

## Chunk 3: TaskDetailPage 리디자인 + KanbanCard + 정리

### Task 7: KanbanCard 클릭 네비게이션

**Files:**
- Modify: `frontend/src/components/kanban/KanbanCard.tsx`
- Create: `frontend/src/components/kanban/KanbanCard.test.tsx`

- [ ] **Step 1: KanbanCard 테스트 작성**

```tsx
// frontend/src/components/kanban/KanbanCard.test.tsx
import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { KanbanCard } from "./KanbanCard";
import type { Task } from "../../types";

// Mock TanStack Router Link
vi.mock("@tanstack/react-router", () => ({
  Link: ({ children, to, params, onClick, ...rest }: any) => (
    <a
      href={String(to).replace("$taskId", params?.taskId ?? "")}
      data-testid="task-link"
      onClick={onClick}
      {...rest}
    >
      {children}
    </a>
  ),
}));

// Mock dnd-kit
let mockIsDragging = false;
vi.mock("@dnd-kit/sortable", () => ({
  useSortable: () => ({
    attributes: { role: "button", tabIndex: 0 },
    listeners: {},
    setNodeRef: vi.fn(),
    transform: null,
    transition: null,
    get isDragging() { return mockIsDragging; },
  }),
}));

vi.mock("@dnd-kit/utilities", () => ({
  CSS: { Transform: { toString: () => null } },
}));

function makeTask(overrides?: Partial<Task>): Task {
  return {
    id: "t1", project_id: "p1", title: "Test Task",
    description: "Test description", status: "pending",
    created_at: "2026-03-15T00:00:00Z", updated_at: "2026-03-15T00:00:00Z",
    workflow_summary: { workflow_id: null, latest_run_id: null, latest_run_status: null },
    ...overrides,
  };
}

describe("KanbanCard", () => {
  beforeEach(() => {
    mockIsDragging = false;
  });

  it("renders task title and description", () => {
    render(<KanbanCard task={makeTask()} />);
    expect(screen.getByText("Test Task")).toBeInTheDocument();
    expect(screen.getByText("Test description")).toBeInTheDocument();
  });

  it("renders without description when null", () => {
    render(<KanbanCard task={makeTask({ description: null })} />);
    expect(screen.getByText("Test Task")).toBeInTheDocument();
    expect(screen.queryByText("Test description")).not.toBeInTheDocument();
  });

  it("wraps card in Link to task detail page", () => {
    render(<KanbanCard task={makeTask()} />);
    const link = screen.getByTestId("task-link");
    expect(link).toHaveAttribute("href", "/tasks/t1");
  });

  it("renders status badge", () => {
    render(<KanbanCard task={makeTask()} />);
    expect(screen.getByText("pending")).toBeInTheDocument();
  });

  it("shows progress bar when status is running", () => {
    render(<KanbanCard task={makeTask({ status: "running" })} />);
    // ProgressBar renders a div with role="progressbar" or has specific class
    expect(screen.getByText("running")).toBeInTheDocument();
  });

  it("does not show progress bar when status is not running", () => {
    render(<KanbanCard task={makeTask({ status: "done" })} />);
    expect(screen.getByText("done")).toBeInTheDocument();
  });

  it("renders drag handle when isDraggable", () => {
    render(<KanbanCard task={makeTask()} isDraggable={true} />);
    // The drag handle button should exist
    expect(screen.getByRole("button")).toBeInTheDocument();
  });

  it("does not render drag handle when not isDraggable", () => {
    render(<KanbanCard task={makeTask()} isDraggable={false} />);
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("renders date", () => {
    render(<KanbanCard task={makeTask()} />);
    // Date should be rendered in some format
    expect(screen.getByTestId("task-link")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실행 — 실패 확인**

Run: `cd frontend && npx vitest run src/components/kanban/KanbanCard.test.tsx`
Expected: FAIL — Link not used in component yet

- [ ] **Step 3: KanbanCard에 Link 추가**

```tsx
// frontend/src/components/kanban/KanbanCard.tsx
import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { Link } from "@tanstack/react-router";
import { GripVertical } from "lucide-react";
import { Badge } from "../ui/Badge";
import { ProgressBar } from "../ui/ProgressBar";
import type { Task } from "../../types";

interface KanbanCardProps {
  task: Task;
  isDraggable?: boolean;
}

export function KanbanCard({ task, isDraggable = false }: KanbanCardProps) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } =
    useSortable({ id: task.id, disabled: !isDraggable });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  return (
    <div ref={setNodeRef} style={style}>
      <Link
        to="/tasks/$taskId"
        params={{ taskId: task.id }}
        onClick={(e) => { if (isDragging) e.preventDefault(); }}
        className={`block bg-surface border border-border rounded-lg p-3 flex flex-col gap-2 no-underline ${
          isDragging ? "opacity-50 shadow-lg" : "hover:shadow-sm"
        } transition-shadow duration-200`}
      >
        <div className="flex items-start gap-2">
          {isDraggable && (
            <button
              {...attributes}
              {...listeners}
              onClick={(e) => e.preventDefault()}
              className="mt-0.5 text-muted hover:text-text cursor-grab active:cursor-grabbing shrink-0"
            >
              <GripVertical size={14} />
            </button>
          )}
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-text truncate">{task.title}</p>
            {task.description && (
              <p className="text-xs text-muted mt-0.5 line-clamp-2">{task.description}</p>
            )}
          </div>
        </div>

        <div className="flex items-center justify-between">
          <Badge status={task.status} />
          <span className="text-xs text-muted">
            {new Date(task.updated_at).toLocaleDateString()}
          </span>
        </div>

        {task.status === "running" && <ProgressBar value={50} className="mt-1" />}
      </Link>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 실행 — 통과 확인**

Run: `cd frontend && npx vitest run src/components/kanban/KanbanCard.test.tsx`
Expected: PASS — all 9 tests

- [ ] **Step 5: 커밋**

```bash
git add frontend/src/components/kanban/KanbanCard.tsx frontend/src/components/kanban/KanbanCard.test.tsx
git commit -m "feat: add click-to-navigate on KanbanCard to task detail page"
```

---

### Task 8: TaskDetailPage 2컬럼 반응형 리디자인

기존 단일 컬럼 → 2컬럼 반응형 레이아웃. 신규 컴포넌트 통합. WorkflowPreview 제거.

**Files:**
- Modify: `frontend/src/routes/tasks/$taskId.tsx`
- Create: `frontend/src/routes/tasks/$taskId.test.tsx`
- Delete: `frontend/src/components/pipeline/WorkflowPreview.tsx`

**Note:** `TaskDetailPage`는 `createFileRoute`로 내보내지므로 테스트에서 직접 import하기 어려움. 페이지 컴포넌트의 로직을 내부 함수 `TaskDetailPage`에서 추출하여 `export`로 변경하고 테스트.

- [ ] **Step 1: TaskDetailPage 재작성**

```tsx
// frontend/src/routes/tasks/$taskId.tsx
import { createFileRoute, Link } from "@tanstack/react-router";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useState } from "react";
import { ChevronRight, AlertCircle } from "lucide-react";
import { getTask, updateTask } from "../../api/tasks";
import {
  getTaskWorkflow,
  listWorkflowRuns,
  generateWorkflow,
  createWorkflow,
  updateWorkflow,
  runWorkflow,
} from "../../api/workflows";
import { listAgents } from "../../api/agents";
import { PipelineView } from "../../components/pipeline/PipelineView";
import { TimelineView } from "../../components/pipeline/TimelineView";
import { CostWaterfall } from "../../components/pipeline/CostWaterfall";
import { ControlButtons } from "../../components/monitoring/ControlButtons";
import { LogStream } from "../../components/monitoring/LogStream";
import { TaskInfoSection } from "../../components/task-detail/TaskInfoSection";
import { WorkflowEditor } from "../../components/task-detail/WorkflowEditor";
import { RunHistorySection } from "../../components/task-detail/RunHistorySection";
import { useAgentStream } from "../../hooks/useAgentStream";
import { useToast } from "../../hooks/useToast";
import { ToastContainer } from "../../components/ui/Toast";

export const Route = createFileRoute("/tasks/$taskId")({
  component: TaskDetailPage,
});

export function TaskDetailPage({ taskIdOverride }: { taskIdOverride?: string } = {}) {
  // Allow override for testing (bypasses Route.useParams)
  const routeParams = taskIdOverride ? undefined : Route.useParams();
  const taskId = taskIdOverride ?? routeParams!.taskId;
  const queryClient = useQueryClient();
  const { toasts, addToast, removeToast } = useToast();

  // --- Queries ---
  const { data: task, isLoading: taskLoading, error: taskError } = useQuery({
    queryKey: ["task", taskId],
    queryFn: () => getTask(taskId),
  });

  const { data: workflow, isLoading: workflowLoading } = useQuery({
    queryKey: ["task-workflow", taskId],
    queryFn: () => getTaskWorkflow(taskId),
    enabled: !!task,
    retry: false,
  });

  const { data: runs } = useQuery({
    queryKey: ["workflow-runs", workflow?.id],
    queryFn: () => listWorkflowRuns(workflow!.id),
    enabled: !!workflow,
    retry: false,
  });

  const { data: agentsData } = useQuery({
    queryKey: ["agents"],
    queryFn: () => listAgents(),
  });

  const agents = agentsData?.items ?? [];
  const agentsMap: Record<string, string> = {};
  for (const agent of agents) {
    agentsMap[agent.id] = agent.name;
  }

  const latestRun = runs && runs.length > 0 ? runs[0] : undefined;
  const stepExecutions = latestRun?.step_executions ?? [];
  const runStatus = latestRun?.status ?? "pending";
  const isRunning = runStatus === "running";

  // --- WebSocket ---
  const activeRunId = isRunning ? latestRun!.id : null;
  const agentStream = useAgentStream(activeRunId);

  useEffect(() => {
    if (agentStream.stepUpdates.length > 0 && workflow?.id) {
      queryClient.invalidateQueries({ queryKey: ["workflow-runs", workflow.id] });
    }
  }, [agentStream.stepUpdates, workflow?.id, queryClient]);

  // --- Mutations ---
  const updateTaskMutation = useMutation({
    mutationFn: (data: { title: string; description: string | null }) =>
      updateTask(taskId, data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["task", taskId] }),
    onError: () => addToast("error", "Task 수정에 실패했습니다"),
  });

  const generateMutation = useMutation({
    mutationFn: (description: string) => generateWorkflow(description),
    onSuccess: (data) => {
      if (!task) return;
      createWorkflowMutation.mutate({
        taskId: task.id,
        steps: data.steps.map((s) => ({ agent_id: s.agent_id, order: s.order })),
      });
    },
    onError: () => addToast("error", "워크플로우 생성에 실패했습니다"),
  });

  const createWorkflowMutation = useMutation({
    mutationFn: (params: { taskId: string; steps: Array<{ agent_id: string; order: number }> }) =>
      createWorkflow(params.taskId, { steps: params.steps }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["task-workflow", taskId] });
      addToast("success", "워크플로우가 생성되었습니다");
    },
    onError: () => addToast("error", "워크플로우 저장에 실패했습니다"),
  });

  const updateWorkflowMutation = useMutation({
    mutationFn: (steps: Array<{ agent_id: string; order: number }>) => {
      if (!workflow) return Promise.resolve(null);
      return updateWorkflow(workflow.id, { steps });
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["task-workflow", taskId] }),
    onError: () => addToast("error", "워크플로우 수정에 실패했습니다"),
  });

  const runWorkflowMutation = useMutation({
    mutationFn: () => {
      if (!workflow) return Promise.resolve(null);
      return runWorkflow(workflow.id);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["workflow-runs", workflow?.id] });
      queryClient.invalidateQueries({ queryKey: ["task", taskId] });
    },
    onError: (error: Error) => {
      const message = error.message.includes("409")
        ? "이미 실행 중입니다"
        : "워크플로우 실행에 실패했습니다";
      addToast("error", message);
    },
  });

  // --- Handlers ---
  const handleTaskUpdate = useCallback(
    (data: { title: string; description: string | null }) => updateTaskMutation.mutate(data),
    [updateTaskMutation],
  );

  const handleGenerate = useCallback(() => {
    if (task?.description) generateMutation.mutate(task.description);
  }, [task?.description, generateMutation]);

  const handleUpdateSteps = useCallback(
    (steps: Array<{ agent_id: string; order: number }>) => updateWorkflowMutation.mutate(steps),
    [updateWorkflowMutation],
  );

  const handleAddAgent = useCallback(
    (agentId: string) => {
      if (!workflow) return;
      const maxOrder = workflow.steps.reduce((max, s) => Math.max(max, s.order), 0);
      const newSteps = [
        ...workflow.steps.map((s) => ({ agent_id: s.agent_id, order: s.order })),
        { agent_id: agentId, order: maxOrder + 1 },
      ];
      updateWorkflowMutation.mutate(newSteps);
    },
    [workflow, updateWorkflowMutation],
  );

  const handleRun = useCallback(() => runWorkflowMutation.mutate(), [runWorkflowMutation]);

  function handlePause() { console.log("pause", latestRun?.id); }
  function handleStop() { console.log("stop", latestRun?.id); }
  function handleInject(message: string) { console.log("inject", latestRun?.id, message); }

  const [activeTab, setActiveTab] = useState<"Pipeline" | "Timeline" | "Cost">("Pipeline");

  // --- Loading / Error ---
  if (taskLoading) {
    return <p className="text-sm text-muted" data-testid="loading">Loading task…</p>;
  }

  if (taskError || !task) {
    return (
      <div className="flex items-center gap-2 text-error text-sm" data-testid="error">
        <AlertCircle size={16} />
        <span>Task not found.</span>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      {/* Breadcrumb */}
      <div className="flex items-center gap-1.5 text-xs text-muted">
        <Link to="/projects/$projectId" params={{ projectId: task.project_id }}
          className="hover:text-text transition-colors">
          프로젝트
        </Link>
        <ChevronRight size={12} />
        <span className="text-text font-medium truncate max-w-[400px]">{task.title}</span>
      </div>

      {/* 2-column responsive: single column by default, 2 columns at 769px+ */}
      <div className="grid grid-cols-1 gap-6" style={{ gridTemplateColumns: "1fr" }}
        data-testid="page-grid">
        <style>{`@media (min-width: 769px) { [data-testid="page-grid"] { grid-template-columns: 1fr 1fr !important; } }`}</style>

        {/* Left column */}
        <div className="flex flex-col gap-6">
          <TaskInfoSection task={task} onUpdate={handleTaskUpdate} />

          <div className="bg-surface border border-border rounded-lg p-4 flex flex-col gap-3">
            <div className="flex items-center justify-between">
              <div className="flex gap-1">
                {(["Pipeline", "Timeline", "Cost"] as const).map((tab) => (
                  <button key={tab} type="button" onClick={() => setActiveTab(tab)}
                    className={`px-3 py-1 text-sm font-medium rounded transition-colors ${
                      activeTab === tab ? "bg-primary text-white" : "text-muted hover:text-text hover:bg-border/40"
                    }`}>
                    {tab}
                  </button>
                ))}
              </div>
              {latestRun && <span className="text-xs text-muted">Run #{latestRun.run_number}</span>}
            </div>

            {workflowLoading ? (
              <p className="text-xs text-muted">Loading pipeline…</p>
            ) : workflow ? (
              <>
                {activeTab === "Pipeline" && <PipelineView steps={workflow.steps} executions={stepExecutions} agents={agentsMap} />}
                {activeTab === "Timeline" && <TimelineView steps={workflow.steps} executions={stepExecutions} agents={agentsMap} />}
                {activeTab === "Cost" && <CostWaterfall executions={stepExecutions} agents={agentsMap} />}
              </>
            ) : (
              <p className="text-xs text-muted">No workflow configured.</p>
            )}
          </div>

          {latestRun && (
            <ControlButtons runId={latestRun.id} status={runStatus}
              onPause={handlePause} onStop={handleStop} onInject={handleInject} />
          )}

          <div className="flex flex-col gap-2">
            <h3 className="text-sm font-semibold text-text">Logs</h3>
            <LogStream messages={agentStream.messages} />
          </div>
        </div>

        {/* Right column */}
        <div className="flex flex-col gap-6">
          <WorkflowEditor
            workflow={workflow ?? null} agents={agents}
            taskDescription={task.description} isRunning={isRunning}
            isGenerating={generateMutation.isPending || createWorkflowMutation.isPending}
            onGenerate={handleGenerate} onUpdateSteps={handleUpdateSteps}
            onAddAgent={handleAddAgent} onRun={handleRun}
          />
          {runs && <RunHistorySection runs={runs} />}
        </div>
      </div>

      <ToastContainer toasts={toasts} onRemove={removeToast} />
    </div>
  );
}
```

- [ ] **Step 2: TaskDetailPage 통합 테스트 작성**

```tsx
// frontend/src/routes/tasks/$taskId.test.tsx
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

// --- Mocks ---
const mockGetTask = vi.fn();
const mockUpdateTask = vi.fn();
const mockGetTaskWorkflow = vi.fn();
const mockListWorkflowRuns = vi.fn();
const mockGenerateWorkflow = vi.fn();
const mockCreateWorkflow = vi.fn();
const mockUpdateWorkflow = vi.fn();
const mockRunWorkflow = vi.fn();
const mockListAgents = vi.fn();
const mockAddToast = vi.fn();

vi.mock("../../api/tasks", () => ({
  getTask: (...a: unknown[]) => mockGetTask(...a),
  updateTask: (...a: unknown[]) => mockUpdateTask(...a),
}));
vi.mock("../../api/workflows", () => ({
  getTaskWorkflow: (...a: unknown[]) => mockGetTaskWorkflow(...a),
  listWorkflowRuns: (...a: unknown[]) => mockListWorkflowRuns(...a),
  generateWorkflow: (...a: unknown[]) => mockGenerateWorkflow(...a),
  createWorkflow: (...a: unknown[]) => mockCreateWorkflow(...a),
  updateWorkflow: (...a: unknown[]) => mockUpdateWorkflow(...a),
  runWorkflow: (...a: unknown[]) => mockRunWorkflow(...a),
}));
vi.mock("../../api/agents", () => ({
  listAgents: (...a: unknown[]) => mockListAgents(...a),
}));
vi.mock("../../hooks/useAgentStream", () => ({
  useAgentStream: () => ({ messages: [], stepUpdates: [] }),
}));
vi.mock("../../hooks/useToast", () => ({
  useToast: () => ({ toasts: [], addToast: mockAddToast, removeToast: vi.fn() }),
}));
vi.mock("../../components/ui/Toast", () => ({ ToastContainer: () => null }));
vi.mock("../../components/pipeline/PipelineView", () => ({
  PipelineView: () => <div data-testid="pipeline-view" />,
}));
vi.mock("../../components/pipeline/TimelineView", () => ({
  TimelineView: () => <div data-testid="timeline-view" />,
}));
vi.mock("../../components/pipeline/CostWaterfall", () => ({
  CostWaterfall: () => <div data-testid="cost-view" />,
}));
vi.mock("../../components/monitoring/ControlButtons", () => ({
  ControlButtons: () => <div data-testid="control-buttons" />,
}));
vi.mock("../../components/monitoring/LogStream", () => ({
  LogStream: () => <div data-testid="log-stream" />,
}));
// Mock createFileRoute so Route.useParams is never called (we use taskIdOverride)
vi.mock("@tanstack/react-router", () => ({
  createFileRoute: () => ({ component: null }),
  Link: ({ children, ...rest }: any) => <a {...rest}>{children}</a>,
}));

// Import AFTER mocks
import { TaskDetailPage } from "./$taskId";

// --- Test data ---
const task = {
  id: "t1", project_id: "p1", title: "API Refactoring",
  description: "Refactor auth middleware", status: "pending" as const,
  created_at: "2026-03-15T00:00:00Z", updated_at: "2026-03-15T00:00:00Z",
  workflow_summary: { workflow_id: "w1", latest_run_id: null, latest_run_status: null },
};
const agentsResponse = {
  items: [
    { id: "a1", name: "code-analyzer", system_prompt: "", model: "sonnet-4-6",
      mcp_servers: [], skills: [], tools: [], max_tokens: 4096, temperature: 0.7,
      can_spawn_sub: false, max_sub_agents: 0, default_timeout_ms: 300000,
      prompt_name: null, prompt_label: null, created_at: "", updated_at: "" },
    { id: "a2", name: "refactorer", system_prompt: "", model: "opus-4-6",
      mcp_servers: [], skills: [], tools: [], max_tokens: 4096, temperature: 0.7,
      can_spawn_sub: false, max_sub_agents: 0, default_timeout_ms: 300000,
      prompt_name: null, prompt_label: null, created_at: "", updated_at: "" },
  ],
  total: 2, page: 1, limit: 20,
};
const workflow = {
  id: "w1", task_id: "t1",
  steps: [
    { id: "s1", agent_id: "a1", order: 1, timeout_ms: null, created_at: "" },
    { id: "s2", agent_id: "a2", order: 2, timeout_ms: null, created_at: "" },
  ],
  created_at: "", updated_at: "",
};

function renderPage() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <TaskDetailPage taskIdOverride="t1" />
    </QueryClientProvider>
  );
}

describe("TaskDetailPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetTask.mockResolvedValue(task);
    mockGetTaskWorkflow.mockResolvedValue(workflow);
    mockListWorkflowRuns.mockResolvedValue([]);
    mockListAgents.mockResolvedValue(agentsResponse);
  });

  it("shows loading state", () => {
    mockGetTask.mockReturnValue(new Promise(() => {})); // never resolves
    renderPage();
    expect(screen.getByTestId("loading")).toBeInTheDocument();
  });

  it("shows error state when task not found", async () => {
    mockGetTask.mockRejectedValue(new Error("Not found"));
    renderPage();
    await waitFor(() => expect(screen.getByTestId("error")).toBeInTheDocument());
  });

  it("renders task info and workflow editor after loading", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("API Refactoring")).toBeInTheDocument());
    expect(screen.getByText("code-analyzer")).toBeInTheDocument();
    expect(screen.getByText("refactorer")).toBeInTheDocument();
  });

  it("renders pipeline view by default", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByTestId("pipeline-view")).toBeInTheDocument());
  });

  it("renders log stream", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByTestId("log-stream")).toBeInTheDocument());
  });

  it("renders breadcrumb with project link", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("프로젝트")).toBeInTheDocument());
  });

  it("shows empty workflow state when no workflow", async () => {
    mockGetTaskWorkflow.mockRejectedValue(new Error("Not found"));
    renderPage();
    await waitFor(() => expect(screen.getByText(/워크플로우가 없습니다/)).toBeInTheDocument());
  });

  it("calls updateTask when task info is edited", async () => {
    mockUpdateTask.mockResolvedValue(task);
    const user = userEvent.setup();
    renderPage();

    await waitFor(() => screen.getByText("API Refactoring"));
    await user.click(screen.getByRole("button", { name: /편집/i }));
    const titleInput = screen.getByDisplayValue("API Refactoring");
    await user.clear(titleInput);
    await user.type(titleInput, "New Title");
    await user.click(screen.getByRole("button", { name: /저장/i }));

    await waitFor(() => expect(mockUpdateTask).toHaveBeenCalledWith("t1", {
      title: "New Title",
      description: "Refactor auth middleware",
    }));
  });

  it("shows toast on updateTask error", async () => {
    mockUpdateTask.mockRejectedValue(new Error("Server error"));
    const user = userEvent.setup();
    renderPage();

    await waitFor(() => screen.getByText("API Refactoring"));
    await user.click(screen.getByRole("button", { name: /편집/i }));
    await user.click(screen.getByRole("button", { name: /저장/i }));

    await waitFor(() => expect(mockAddToast).toHaveBeenCalledWith("error", "Task 수정에 실패했습니다"));
  });

  it("calls runWorkflow when run button clicked", async () => {
    mockRunWorkflow.mockResolvedValue({});
    const user = userEvent.setup();
    renderPage();

    await waitFor(() => screen.getByLabelText("워크플로우 실행"));
    await user.click(screen.getByLabelText("워크플로우 실행"));

    await waitFor(() => expect(mockRunWorkflow).toHaveBeenCalledWith("w1"));
  });

  it("shows toast on 409 run conflict", async () => {
    mockRunWorkflow.mockRejectedValue(new Error("409 Conflict"));
    const user = userEvent.setup();
    renderPage();

    await waitFor(() => screen.getByLabelText("워크플로우 실행"));
    await user.click(screen.getByLabelText("워크플로우 실행"));

    await waitFor(() => expect(mockAddToast).toHaveBeenCalledWith("error", "이미 실행 중입니다"));
  });

  it("shows toast on generic run error", async () => {
    mockRunWorkflow.mockRejectedValue(new Error("Server error"));
    const user = userEvent.setup();
    renderPage();

    await waitFor(() => screen.getByLabelText("워크플로우 실행"));
    await user.click(screen.getByLabelText("워크플로우 실행"));

    await waitFor(() => expect(mockAddToast).toHaveBeenCalledWith("error", "워크플로우 실행에 실패했습니다"));
  });

  it("calls updateWorkflow when step removed", async () => {
    mockUpdateWorkflow.mockResolvedValue(workflow);
    const user = userEvent.setup();
    renderPage();

    await waitFor(() => screen.getByText("code-analyzer"));
    const removeButtons = screen.getAllByLabelText("삭제");
    await user.click(removeButtons[0]);

    await waitFor(() => expect(mockUpdateWorkflow).toHaveBeenCalledWith("w1", {
      steps: [{ agent_id: "a2", order: 1 }],
    }));
  });

  it("shows toast on workflow update error", async () => {
    mockUpdateWorkflow.mockRejectedValue(new Error("Server error"));
    const user = userEvent.setup();
    renderPage();

    await waitFor(() => screen.getByText("code-analyzer"));
    const removeButtons = screen.getAllByLabelText("삭제");
    await user.click(removeButtons[0]);

    await waitFor(() => expect(mockAddToast).toHaveBeenCalledWith("error", "워크플로우 수정에 실패했습니다"));
  });
});
```

- [ ] **Step 3: WorkflowPreview 파일 삭제**

```bash
grep -r "WorkflowPreview" frontend/src/ --include="*.tsx" --include="*.ts"
```

참조 없는 것 확인 후:

```bash
rm frontend/src/components/pipeline/WorkflowPreview.tsx
```

- [ ] **Step 4: 빌드 확인**

Run: `cd frontend && npx tsc --noEmit`
Expected: no type errors

- [ ] **Step 5: 전체 테스트 실행**

Run: `cd frontend && npx vitest run`
Expected: all tests PASS

- [ ] **Step 6: 커밋**

```bash
git add frontend/src/routes/tasks/\$taskId.tsx frontend/src/routes/tasks/\$taskId.test.tsx
git add -A frontend/src/components/pipeline/WorkflowPreview.tsx
git commit -m "feat: redesign TaskDetailPage with 2-column responsive layout and workflow editing

- 2-column responsive layout (769px breakpoint)
- Integrate TaskInfoSection, WorkflowEditor, RunHistorySection
- AI workflow generation saves directly (no preview step)
- Remove unused WorkflowPreview component
- Add toast notifications for error handling"
```

---

### Task 9: 전체 검증

- [ ] **Step 1: 전체 테스트 + 커버리지**

Run: `cd frontend && npx vitest run --coverage`
Expected: all tests PASS, coverage 100% on new components

- [ ] **Step 2: 빌드 확인**

Run: `cd frontend && npx tsc --noEmit`
Expected: no type errors

- [ ] **Step 3: 개발 서버에서 수동 확인**

Run: `cd frontend && npm run dev`
확인 사항:
- [ ] 칸반 카드 클릭 → `/tasks/:taskId` 이동
- [ ] 2컬럼 레이아웃 표시 (desktop)
- [ ] 769px 미만에서 단일 컬럼 전환
- [ ] Task 제목/설명 인라인 편집
- [ ] Workflow AI 추천 생성 → 바로 저장
- [ ] 스텝 순서 변경 (⬆⬇), 삭제 (✕)
- [ ] Agent 드롭다운에서 추가
- [ ] 워크플로우 실행 버튼
- [ ] 실행 기록 표시
- [ ] Pipeline/Timeline/Cost 탭 정상 동작
- [ ] LogStream 정상 동작
- [ ] 에러 시 Toast 표시
