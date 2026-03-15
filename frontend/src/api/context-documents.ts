import { apiFetch } from "./client";

export interface ContextDocument {
  id: string;
  name: string;
  content: string;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export async function listContextDocuments(tag?: string): Promise<ContextDocument[]> {
  const params = tag ? `?tag=${encodeURIComponent(tag)}` : "";
  return apiFetch(`/context-documents${params}`);
}

export async function createContextDocument(data: {
  name: string;
  content: string;
  tags: string[];
}): Promise<ContextDocument> {
  return apiFetch("/context-documents", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function deleteContextDocument(id: string): Promise<void> {
  return apiFetch(`/context-documents/${id}`, { method: "DELETE" });
}
