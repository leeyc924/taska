import { describe, it, expect, vi, beforeEach } from "vitest";

const mockApiFetch = vi.fn();
vi.mock("./client", () => ({
  apiFetch: (...args: unknown[]) => mockApiFetch(...args),
}));

const { updateTask, getTask, createTask, deleteTask, listTasks } = await import(
  "./tasks"
);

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
    expect(mockApiFetch).toHaveBeenCalledWith("/tasks/t1", {
      method: "DELETE",
    });
  });

  it("listTasks builds query string with params", async () => {
    mockApiFetch.mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      limit: 20,
    });
    await listTasks("p1", { status: "running", page: 2, limit: 10 });
    expect(mockApiFetch).toHaveBeenCalledWith(
      "/projects/p1/tasks?status=running&page=2&limit=10"
    );
  });

  it("listTasks works without params", async () => {
    mockApiFetch.mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      limit: 20,
    });
    await listTasks("p1");
    expect(mockApiFetch).toHaveBeenCalledWith("/projects/p1/tasks");
  });
});
