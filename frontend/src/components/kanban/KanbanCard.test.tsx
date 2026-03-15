import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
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

  it("renders drag handle when isDraggable", () => {
    render(<KanbanCard task={makeTask()} isDraggable={true} />);
    expect(screen.getByRole("button")).toBeInTheDocument();
  });

  it("does not render drag handle when not isDraggable", () => {
    render(<KanbanCard task={makeTask()} isDraggable={false} />);
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });
});
