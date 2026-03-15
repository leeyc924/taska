import { apiFetch } from "./client";
import type { Workflow, WorkflowRun, PaginatedResponse, StepExecution } from "../types";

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

export function runFromStep(
  workflowId: string,
  stepOrder: number,
  contextSnapshot: Record<string, unknown>
): Promise<WorkflowRun> {
  return apiFetch<WorkflowRun>(`/workflows/${workflowId}/run-from-step`, {
    method: "POST",
    body: JSON.stringify({ step_order: stepOrder, context_snapshot: contextSnapshot }),
  });
}

export interface SuggestedStep {
  agent_id: string;
  order: number;
  rationale: string;
}

export interface GenerateWorkflowResponse {
  steps: SuggestedStep[];
}

export function generateWorkflow(
  taskDescription: string,
): Promise<GenerateWorkflowResponse> {
  return apiFetch<GenerateWorkflowResponse>("/workflows/generate", {
    method: "POST",
    body: JSON.stringify({ task_description: taskDescription }),
  });
}

export function scoreExecution(
  executionId: string,
  score: number,
): Promise<StepExecution> {
  return apiFetch<StepExecution>(`/step-executions/${executionId}/score`, {
    method: "POST",
    body: JSON.stringify({ score, source: "manual" }),
  });
}

export interface AutoScoreResult {
  score: number;
  source: string;
  details: Record<string, unknown>;
}

export function autoScoreExecution(
  executionId: string,
): Promise<AutoScoreResult> {
  return apiFetch<AutoScoreResult>(`/step-executions/${executionId}/auto-score`, {
    method: "POST",
  });
}

export function pauseRun(runId: string): Promise<{ status: string }> {
  return apiFetch<{ status: string }>(`/workflow-runs/${runId}/pause`, {
    method: "POST",
  });
}

export function resumeRun(runId: string): Promise<{ status: string }> {
  return apiFetch<{ status: string }>(`/workflow-runs/${runId}/resume`, {
    method: "POST",
  });
}
