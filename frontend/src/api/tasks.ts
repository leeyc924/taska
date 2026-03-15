import { apiFetch } from "./client";
import type { Task, PaginatedResponse, TaskStatus } from "../types";

export interface ListTasksParams {
  status?: TaskStatus;
  page?: number;
  limit?: number;
}

export function listTasks(
  projectId: string,
  params?: ListTasksParams
): Promise<PaginatedResponse<Task>> {
  const query = new URLSearchParams();
  if (params?.status) query.set("status", params.status);
  if (params?.page !== undefined) query.set("page", String(params.page));
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const qs = query.toString();
  return apiFetch<PaginatedResponse<Task>>(
    `/projects/${projectId}/tasks${qs ? `?${qs}` : ""}`
  );
}

export function getTask(id: string): Promise<Task> {
  return apiFetch<Task>(`/tasks/${id}`);
}

export function createTask(
  projectId: string,
  data: { title: string; description?: string }
): Promise<Task> {
  return apiFetch<Task>(`/projects/${projectId}/tasks`, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function updateTask(
  id: string,
  data: Partial<{ title: string; description: string; status: TaskStatus }>
): Promise<Task> {
  return apiFetch<Task>(`/tasks/${id}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function deleteTask(id: string): Promise<void> {
  return apiFetch<void>(`/tasks/${id}`, { method: "DELETE" });
}
