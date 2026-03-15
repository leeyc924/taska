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
vi.mock("@tanstack/react-router", () => ({
  createFileRoute: () => () => ({ useParams: () => ({ taskId: "t1" }) }),
  lazyRouteComponent: (fn: any) => fn,
  Link: ({ children, ...rest }: any) => <a {...rest}>{children}</a>,
}));

import { TaskDetailPage } from "./$taskId";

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
      <TaskDetailPage taskId="t1" />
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
    mockGetTask.mockReturnValue(new Promise(() => {}));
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
    await waitFor(() => expect(screen.getByRole("heading", { name: "API Refactoring" })).toBeInTheDocument());
    // Agent names appear in both step items and dropdown options (wait for workflow to load)
    await waitFor(() => expect(screen.getAllByText("code-analyzer").length).toBeGreaterThan(0));
    expect(screen.getAllByText("refactorer").length).toBeGreaterThan(0);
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

    await waitFor(() => screen.getByRole("heading", { name: "API Refactoring" }));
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

    await waitFor(() => screen.getByRole("heading", { name: "API Refactoring" }));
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

    await waitFor(() => screen.getAllByText("code-analyzer"));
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

    await waitFor(() => screen.getAllByText("code-analyzer"));
    const removeButtons = screen.getAllByLabelText("삭제");
    await user.click(removeButtons[0]);

    await waitFor(() => expect(mockAddToast).toHaveBeenCalledWith("error", "워크플로우 수정에 실패했습니다"));
  });

  it("switches to Timeline tab", async () => {
    const user = userEvent.setup();
    renderPage();
    await waitFor(() => screen.getByText("Timeline"));
    await user.click(screen.getByText("Timeline"));
    await waitFor(() => expect(screen.getByTestId("timeline-view")).toBeInTheDocument());
  });

  it("switches to Cost tab", async () => {
    const user = userEvent.setup();
    renderPage();
    await waitFor(() => screen.getByText("Cost"));
    await user.click(screen.getByText("Cost"));
    await waitFor(() => expect(screen.getByTestId("cost-view")).toBeInTheDocument());
  });

  it("shows no workflow configured when workflow loading fails", async () => {
    mockGetTaskWorkflow.mockRejectedValue(new Error("Not found"));
    renderPage();
    await waitFor(() => expect(screen.getByText("No workflow configured.")).toBeInTheDocument());
  });

  it("calls generateWorkflow then createWorkflow on AI generate", async () => {
    mockGetTaskWorkflow.mockRejectedValue(new Error("Not found"));
    mockGenerateWorkflow.mockResolvedValue({
      steps: [{ agent_id: "a1", order: 1, rationale: "test" }],
    });
    mockCreateWorkflow.mockResolvedValue(workflow);
    const user = userEvent.setup();
    renderPage();

    await waitFor(() => screen.getByText(/AI 추천 생성/));
    await user.click(screen.getByText(/AI 추천 생성/));

    await waitFor(() => expect(mockGenerateWorkflow).toHaveBeenCalledWith("Refactor auth middleware"));
    await waitFor(() => expect(mockCreateWorkflow).toHaveBeenCalled());
  });

  it("shows toast on generate workflow error", async () => {
    mockGetTaskWorkflow.mockRejectedValue(new Error("Not found"));
    mockGenerateWorkflow.mockRejectedValue(new Error("AI error"));
    const user = userEvent.setup();
    renderPage();

    await waitFor(() => screen.getByText(/AI 추천 생성/));
    await user.click(screen.getByText(/AI 추천 생성/));

    await waitFor(() => expect(mockAddToast).toHaveBeenCalledWith("error", "워크플로우 생성에 실패했습니다"));
  });

  it("adds agent to workflow via dropdown", async () => {
    mockUpdateWorkflow.mockResolvedValue(workflow);
    const user = userEvent.setup();
    renderPage();

    await waitFor(() => screen.getByRole("combobox"));
    await user.selectOptions(screen.getByRole("combobox"), "a2");
    await user.click(screen.getByRole("button", { name: /추가/ }));

    await waitFor(() => expect(mockUpdateWorkflow).toHaveBeenCalledWith("w1", {
      steps: [
        { agent_id: "a1", order: 1 },
        { agent_id: "a2", order: 2 },
        { agent_id: "a2", order: 3 },
      ],
    }));
  });

  it("renders control buttons when there is a run", async () => {
    mockListWorkflowRuns.mockResolvedValue([
      { id: "r1", workflow_id: "w1", run_number: 1, status: "running",
        context: {}, created_at: "", started_at: "", finished_at: null, step_executions: [] },
    ]);
    renderPage();
    await waitFor(() => expect(screen.getByTestId("control-buttons")).toBeInTheDocument());
  });

  it("shows run number when there is a run", async () => {
    mockListWorkflowRuns.mockResolvedValue([
      { id: "r1", workflow_id: "w1", run_number: 3, status: "done",
        context: {}, created_at: "", started_at: "", finished_at: "", step_executions: [] },
    ]);
    renderPage();
    await waitFor(() => {
      const spans = document.querySelectorAll("span.text-xs.text-muted");
      const runSpan = Array.from(spans).find((s) => s.textContent?.includes("Run #3"));
      expect(runSpan).toBeTruthy();
    });
  });
});
