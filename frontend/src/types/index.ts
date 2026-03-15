export type TaskStatus = "pending" | "running" | "paused" | "done" | "failed";
export type RunStatus = "pending" | "running" | "paused" | "done" | "failed";
export type ExecutionStatus = "pending" | "running" | "done" | "failed" | "cancelled" | "skipped";

export interface Project {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
  task_count: number;
  running_count: number;
}

export interface WorkflowSummary {
  workflow_id: string | null;
  latest_run_id: string | null;
  latest_run_status: RunStatus | null;
}

export interface Task {
  id: string;
  project_id: string;
  title: string;
  description: string | null;
  status: TaskStatus;
  created_at: string;
  updated_at: string;
  workflow_summary: WorkflowSummary;
}

export interface SubAgentConfig {
  sub_agent_id: string;
  sub_agent_name: string;
  sub_agent_description: string | null;
  max_calls: number;
  timeout_seconds: number;
  condition: string | null;
  priority: number;
}

export interface Agent {
  id: string;
  name: string;
  system_prompt: string;
  model: string;
  mcp_servers: unknown[];
  skills: string[];
  tools: string[];
  max_tokens: number;
  temperature: number;
  can_spawn_sub: boolean;
  max_sub_agents: number;
  default_timeout_ms: number;
  prompt_name: string | null;
  prompt_label: string | null;
  created_at: string;
  updated_at: string;
  sub_agent_execution_mode: 'autonomous' | 'sequential' | 'parallel';
  sub_agents?: SubAgentConfig[];
}

export interface Step {
  id: string;
  agent_id: string;
  order: number;
  timeout_ms: number | null;
  created_at: string;
}

export interface Workflow {
  id: string;
  task_id: string;
  steps: Step[];
  created_at: string;
  updated_at: string;
}

export interface StepExecution {
  id: string;
  step_id: string;
  parent_execution_id: string | null;
  status: ExecutionStatus;
  retry_count: number;
  input_context: Record<string, unknown> | null;
  output_context: Record<string, unknown> | null;
  artifacts: string[];
  token_usage: { input_tokens?: number; output_tokens?: number };
  routing_decision: { model: string; reason: string } | null;
  estimated_cost: number | null;
  duration_ms: number | null;
  quality_score: number | null;
  score_source: string | null;
  score_details: Record<string, unknown> | null;
  error: string | null;
  started_at: string | null;
  finished_at: string | null;
}

export interface WorkflowRun {
  id: string;
  workflow_id: string;
  run_number: number;
  status: RunStatus;
  context: Record<string, unknown>;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  step_executions: StepExecution[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
}

export interface WsMessage {
  event: string;
  data: Record<string, unknown>;
  timestamp: string;
}
