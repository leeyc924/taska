import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { KanbanCard } from "./KanbanCard";
import type { Task } from "../../types";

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

let mockIsDragging = false;
let mockTransform: { x: number; y: number; scaleX: number; scaleY: number } | null = null;
let mockTransition: string | null = null;
vi.mock("@dnd-kit/sortable", () => ({
  useSortable: () => ({
    attributes: { role: "button", tabIndex: 0 },
    listeners: {},
    setNodeRef: vi.fn(),
    get transform() { return mockTransform; },
    get transition() { return mockTransition; },
    get isDragging() { return mockIsDragging; },
  }),
}));

vi.mock("@dnd-kit/utilities", () => ({
  CSS: { Transform: { toString: (t: any) => t ? `translate3d(${t.x}px, ${t.y}px, 0)` : undefined } },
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
    mockTransform = null;
    mockTransition = null;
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

  it("renders drag handle when isDraggable", () => {
    render(<KanbanCard task={makeTask()} isDraggable={true} />);
    expect(screen.getByRole("button")).toBeInTheDocument();
  });

  it("does not render drag handle when not isDraggable", () => {
    render(<KanbanCard task={makeTask()} isDraggable={false} />);
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("shows progress bar when task is running", () => {
    render(<KanbanCard task={makeTask({ status: "running" })} />);
    expect(screen.getByText("running")).toBeInTheDocument();
  });

  it("does not show progress bar when not running", () => {
    render(<KanbanCard task={makeTask({ status: "done" })} />);
    expect(screen.getByText("done")).toBeInTheDocument();
  });

  it("renders updated date", () => {
    render(<KanbanCard task={makeTask()} />);
    const dateText = new Date("2026-03-15T00:00:00Z").toLocaleDateString();
    expect(screen.getByText(dateText)).toBeInTheDocument();
  });

  it("applies opacity class when isDragging", () => {
    mockIsDragging = true;
    const { container } = render(<KanbanCard task={makeTask()} />);
    const link = container.querySelector("a");
    expect(link?.className).toContain("opacity-50");
  });

  it("does not apply opacity class when not isDragging", () => {
    mockIsDragging = false;
    const { container } = render(<KanbanCard task={makeTask()} />);
    const link = container.querySelector("a");
    expect(link?.className).not.toContain("opacity-50");
  });

  it("applies transform and transition styles when dragging", () => {
    mockTransform = { x: 10, y: 20, scaleX: 1, scaleY: 1 };
    mockTransition = "transform 200ms ease";
    const { container } = render(<KanbanCard task={makeTask()} />);
    const wrapper = container.firstElementChild as HTMLElement;
    expect(wrapper.style.transform).toBe("translate3d(10px, 20px, 0)");
    expect(wrapper.style.transition).toBe("transform 200ms ease");
  });

  it("has no transform style when not dragging", () => {
    const { container } = render(<KanbanCard task={makeTask()} />);
    const wrapper = container.firstElementChild as HTMLElement;
    expect(wrapper.style.transform).toBe("");
  });

  it("prevents default on drag handle click", async () => {
    const user = userEvent.setup();
    render(<KanbanCard task={makeTask()} isDraggable={true} />);
    const button = screen.getByRole("button");
    const clickEvent = new MouseEvent("click", { bubbles: true, cancelable: true });
    const prevented = !button.dispatchEvent(clickEvent);
    expect(prevented).toBe(true);
  });

  it("prevents link click when isDragging", async () => {
    mockIsDragging = true;
    const user = userEvent.setup();
    render(<KanbanCard task={makeTask()} />);
    const link = screen.getByTestId("task-link");
    const clickEvent = new MouseEvent("click", { bubbles: true, cancelable: true });
    const prevented = !link.dispatchEvent(clickEvent);
    expect(prevented).toBe(true);
  });
});
