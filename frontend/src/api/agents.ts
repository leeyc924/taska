import { apiFetch } from "./client";
import type { Agent, PaginatedResponse } from "../types";

export interface AgentCreateData {
  name: string;
  system_prompt: string;
  model: string;
  mcp_servers?: unknown[];
  skills?: string[];
  tools?: string[];
  max_tokens?: number;
  temperature?: number;
  can_spawn_sub?: boolean;
  max_sub_agents?: number;
  default_timeout_ms?: number;
  sub_agent_execution_mode?: 'autonomous' | 'sequential' | 'parallel';
}

export function listAgents(): Promise<PaginatedResponse<Agent>> {
  return apiFetch<PaginatedResponse<Agent>>("/agents");
}

export function getAgent(id: string): Promise<Agent> {
  return apiFetch<Agent>(`/agents/${id}`);
}

export function createAgent(data: AgentCreateData): Promise<Agent> {
  return apiFetch<Agent>("/agents", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function updateAgent(
  id: string,
  data: Partial<AgentCreateData>
): Promise<Agent> {
  return apiFetch<Agent>(`/agents/${id}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export function deleteAgent(id: string): Promise<void> {
  return apiFetch<void>(`/agents/${id}`, { method: "DELETE" });
}
