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
