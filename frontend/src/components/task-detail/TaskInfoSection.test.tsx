import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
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
