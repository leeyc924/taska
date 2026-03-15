import { apiFetch } from "./client";

export interface TokensToday {
  total_input_tokens: number;
  total_output_tokens: number;
  estimated_cost: number;
}

export function getTokensToday(): Promise<TokensToday> {
  return apiFetch<TokensToday>("/stats/tokens-today");
}
