import { apiFetch } from "./client";

export interface Skill {
  id: string;
  name: string;
  description: string;
}

export interface SkillCategory {
  name: string;
  skills: Skill[];
}

export interface SkillsListResponse {
  categories: SkillCategory[];
}

export function listSkills(): Promise<SkillsListResponse> {
  return apiFetch<SkillsListResponse>("/skills");
}
