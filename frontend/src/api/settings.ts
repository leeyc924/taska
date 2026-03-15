import { apiFetch } from "./client";

export interface AppSettings {
  langfuse_host: string;
  langfuse_public_key: string;
  langfuse_secret_key: string;
  artifact_base_path: string;
  default_model: string;
}

export function getSettings(): Promise<AppSettings> {
  return apiFetch<AppSettings>("/settings");
}

export function updateSettings(
  data: Partial<AppSettings>
): Promise<AppSettings> {
  return apiFetch<AppSettings>("/settings", {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export interface ConnectionTestResult {
  success: boolean;
  model?: string;
  latency_ms?: number;
  error?: string;
}

export function testConnection(): Promise<ConnectionTestResult> {
  return apiFetch<ConnectionTestResult>("/settings/test-connection", {
    method: "POST",
  });
}
