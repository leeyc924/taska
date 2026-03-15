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
    expect(screen.getAllByText("code-analyzer").length).toBeGreaterThan(0);
    expect(screen.getAllByText("refactorer").length).toBeGreaterThan(0);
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
    await user.click(removeButtons[0]);
    expect(onUpdateSteps).toHaveBeenCalledWith([{ agent_id: "a2", order: 1 }]);
  });

  it("calls onUpdateSteps when step is moved down", async () => {
    const onUpdateSteps = vi.fn();
    const user = userEvent.setup();
    render(<WorkflowEditor {...defaultProps({ onUpdateSteps })} />);
    const downButtons = screen.getAllByLabelText("아래로 이동");
    await user.click(downButtons[0]);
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
    await user.click(upButtons[1]);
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
    const genButton = screen.getByText(/AI 추천 생성/);
    expect(genButton.closest("button")).toBeDisabled();
  });

  it("shows running state text on run button", () => {
    render(<WorkflowEditor {...defaultProps({ isRunning: true })} />);
    expect(screen.getByText(/실행 중/)).toBeInTheDocument();
  });
});
