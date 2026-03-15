import { apiFetch } from "./client";

export interface McpSearchResult {
  registry_id: string;
  name: string;
  description: string;
  url: string;
}

export interface McpServerResponse {
  id: string;
  name: string;
  registry_id: string | null;
  config: Record<string, unknown>;
  installed_at: string;
}

export interface McpServerCreateData {
  name: string;
  registry_id?: string;
  config?: Record<string, unknown>;
}

export function searchMcpRegistry(
  query: string
): Promise<McpSearchResult[]> {
  return apiFetch<McpSearchResult[]>(
    `/mcp-registry/search?q=${encodeURIComponent(query)}`
  );
}

export function listMcpServers(): Promise<McpServerResponse[]> {
  return apiFetch<McpServerResponse[]>("/mcp-servers");
}

export function installMcpServer(
  data: McpServerCreateData
): Promise<McpServerResponse> {
  return apiFetch<McpServerResponse>("/mcp-servers", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function deleteMcpServer(id: string): Promise<void> {
  return apiFetch<void>(`/mcp-servers/${id}`, { method: "DELETE" });
}
