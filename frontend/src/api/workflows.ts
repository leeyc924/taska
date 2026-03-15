import { apiFetch } from "./client";
import type { Workflow, WorkflowRun, PaginatedResponse } from "../types";

export interface WorkflowCreateData {
  steps?: Array<{
    agent_id: string;
    order?: number;
    timeout_ms?: number;
  }>;
}

export interface ListRunsParams {
  status?: string;
  page?: number;
  limit?: number;
}

export function getTaskWorkflow(taskId: string): Promise<Workflow> {
  return apiFetch<Workflow>(`/tasks/${taskId}/workflow`);
}

export function getWorkflow(id: string): Promise<Workflow> {
  return apiFetch<Workflow>(`/workflows/${id}`);
}

export function listWorkflowRuns(workflowId: string): Promise<WorkflowRun[]> {
  return apiFetch<WorkflowRun[]>(`/workflows/${workflowId}/runs`);
}

export function createWorkflow(
  taskId: string,
  data: WorkflowCreateData
): Promise<Workflow> {
  return apiFetch<Workflow>(`/tasks/${taskId}/workflow`, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function updateWorkflow(
  id: string,
  data: Partial<WorkflowCreateData>
): Promise<Workflow> {
  return apiFetch<Workflow>(`/workflows/${id}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export function runWorkflow(id: string): Promise<WorkflowRun> {
  return apiFetch<WorkflowRun>(`/workflows/${id}/run`, {
    method: "POST",
  });
}

export function listRuns(params?: ListRunsParams): Promise<PaginatedResponse<WorkflowRun>> {
  const query = new URLSearchParams();
  if (params?.status) query.set("status", params.status);
  if (params?.page !== undefined) query.set("page", String(params.page));
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const qs = query.toString();
  return apiFetch<PaginatedResponse<WorkflowRun>>(`/workflow-runs${qs ? `?${qs}` : ""}`);
}

export function getRun(runId: string): Promise<WorkflowRun> {
  return apiFetch<WorkflowRun>(`/workflow-runs/${runId}`);
}
