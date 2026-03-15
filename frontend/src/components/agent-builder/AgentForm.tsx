import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { TagList } from "./TagList";
import { McpServerList } from "./McpServerList";
import { SkillChips } from "./SkillChips";
import { SubAgentSection } from "./SubAgentSection";
import { Button } from "../ui/Button";
import { listAgents } from "../../api/agents";
import type { Agent, SubAgentConfig } from "../../types";

const MODEL_OPTIONS = [
  { value: "auto", label: "Auto" },
  { value: "claude-opus-4-6", label: "Claude Opus 4.6" },
  { value: "claude-sonnet-4-6", label: "Claude Sonnet 4.6" },
  { value: "claude-haiku-4-5", label: "Claude Haiku 4.5" },
];

type PromptSource = "direct" | "langfuse";

export interface AgentFormData {
  name: string;
  model: string;
  system_prompt: string;
  max_tokens: number;
  can_spawn_sub: boolean;
  temperature: number;
  mcp_servers: Array<{ name: string; url: string; status?: "connected" | "disconnected" | "unknown" }>;
  skills: string[];
  tools: string[];
  prompt_name: string | null;
  prompt_label: string | null;
  sub_agent_execution_mode: 'autonomous' | 'sequential' | 'parallel';
  sub_agents: SubAgentConfig[];
}

function defaultFormData(): AgentFormData {
  return {
    name: "",
    model: "auto",
    system_prompt: "",
    max_tokens: 4096,
    can_spawn_sub: false,
    temperature: 0.7,
    mcp_servers: [],
    skills: [],
    tools: [],
    prompt_name: null,
    prompt_label: null,
    sub_agent_execution_mode: "autonomous",
    sub_agents: [],
  };
}

function agentToFormData(agent: Agent): AgentFormData {
  return {
    name: agent.name,
    model: agent.model,
    system_prompt: agent.system_prompt,
    max_tokens: agent.max_tokens,
    can_spawn_sub: agent.can_spawn_sub,
    temperature: agent.temperature,
    mcp_servers: (agent.mcp_servers as Array<{ name: string; url: string; status?: "connected" | "disconnected" | "unknown" }>) ?? [],
    skills: agent.skills,
    tools: agent.tools,
    prompt_name: agent.prompt_name,
    prompt_label: agent.prompt_label,
    sub_agent_execution_mode: agent.sub_agent_execution_mode ?? "autonomous",
    sub_agents: agent.sub_agents ?? [],
  };
}

interface AgentFormProps {
  initial?: Agent;
  onSubmit: (data: AgentFormData) => void;
  isPending?: boolean;
}

export function AgentForm({ initial, onSubmit, isPending = false }: AgentFormProps) {
  const [form, setForm] = useState<AgentFormData>(
    initial ? agentToFormData(initial) : defaultFormData()
  );
  const [promptSource, setPromptSource] = useState<PromptSource>(
    form.prompt_name ? "langfuse" : "direct"
  );

  const { data: allAgentsData } = useQuery({
    queryKey: ["agents"],
    queryFn: listAgents,
    staleTime: 5 * 60 * 1000,
  });

  const parentAgentIds = (allAgentsData?.items ?? [])
    .filter((agent) => (agent.sub_agents ?? []).some((sa) => sa.sub_agent_id === initial?.id))
    .map((agent) => agent.id);

  function update<K extends keyof AgentFormData>(key: K, value: AgentFormData[K]) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    onSubmit(form);
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-6">
      <div className="grid grid-cols-2 gap-6">
        {/* Left Column */}
        <div className="flex flex-col gap-5">
          {/* Name */}
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-text">Agent Name</label>
            <input
              className="border border-border rounded-lg px-3 py-2 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary"
              placeholder="My Agent"
              value={form.name}
              onChange={(e) => update("name", e.target.value)}
              required
            />
          </div>

          {/* Model */}
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-text">Model</label>
            <select
              className="border border-border rounded-lg px-3 py-2 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary cursor-pointer"
              value={form.model}
              onChange={(e) => update("model", e.target.value)}
            >
              {MODEL_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          {/* Prompt Source Toggle */}
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-text">Prompt Source</label>
            <div className="flex gap-2">
              <button
                type="button"
                className={`px-3 py-1.5 text-xs rounded-md border transition-colors ${
                  promptSource === "direct"
                    ? "bg-primary text-white border-primary"
                    : "bg-background text-muted border-border hover:border-primary"
                }`}
                onClick={() => {
                  setPromptSource("direct");
                  update("prompt_name", null);
                  update("prompt_label", null);
                }}
              >
                Direct
              </button>
              <button
                type="button"
                className={`px-3 py-1.5 text-xs rounded-md border transition-colors ${
                  promptSource === "langfuse"
                    ? "bg-primary text-white border-primary"
                    : "bg-background text-muted border-border hover:border-primary"
                }`}
                onClick={() => setPromptSource("langfuse")}
              >
                Langfuse
              </button>
            </div>
          </div>

          {/* System Prompt (Direct) */}
          {promptSource === "direct" && (
            <div className="flex flex-col gap-1.5">
              <label className="text-sm font-medium text-text">System Prompt</label>
              <textarea
                className="border border-border rounded-lg px-3 py-2 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary resize-none"
                placeholder="You are a helpful assistant…"
                rows={6}
                value={form.system_prompt}
                onChange={(e) => update("system_prompt", e.target.value)}
              />
            </div>
          )}

          {/* Langfuse Prompt Config */}
          {promptSource === "langfuse" && (
            <div className="flex flex-col gap-3">
              <div className="flex flex-col gap-1.5">
                <label className="text-sm font-medium text-text">Prompt Name</label>
                <input
                  className="border border-border rounded-lg px-3 py-2 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary"
                  placeholder="my-prompt"
                  value={form.prompt_name ?? ""}
                  onChange={(e) => update("prompt_name", e.target.value || null)}
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <label className="text-sm font-medium text-text">Label</label>
                <input
                  className="border border-border rounded-lg px-3 py-2 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary"
                  placeholder="prod, staging, test"
                  value={form.prompt_label ?? ""}
                  onChange={(e) => update("prompt_label", e.target.value || null)}
                />
              </div>
              <p className="text-xs text-muted">
                Falls back to system prompt if Langfuse is unavailable.
              </p>
            </div>
          )}

          {/* Max Tokens */}
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-text">Max Tokens</label>
            <input
              type="number"
              className="border border-border rounded-lg px-3 py-2 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary"
              value={form.max_tokens}
              onChange={(e) => update("max_tokens", Number(e.target.value))}
              min={256}
              max={200000}
              step={256}
            />
          </div>

          {/* Sub-agent toggle */}
          <label className="flex items-center gap-3 cursor-pointer">
            <div className="relative">
              <input
                type="checkbox"
                className="sr-only"
                checked={form.can_spawn_sub}
                onChange={(e) => update("can_spawn_sub", e.target.checked)}
              />
              <div
                className={`w-10 h-5 rounded-full transition-colors duration-200 ${
                  form.can_spawn_sub ? "bg-primary" : "bg-border"
                }`}
              />
              <div
                className={`absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform duration-200 ${
                  form.can_spawn_sub ? "translate-x-5" : "translate-x-0"
                }`}
              />
            </div>
            <span className="text-sm text-text">Allow sub-agents</span>
          </label>
        </div>

        {/* Right Column */}
        <div className="flex flex-col gap-5">
          {/* MCP Servers */}
          <McpServerList
            servers={form.mcp_servers}
            onChange={(servers) => update("mcp_servers", servers)}
          />

          {/* Skills */}
          <SkillChips
            skills={form.skills}
            onChange={(skills) => update("skills", skills)}
          />

          {/* SubAgents */}
          <SubAgentSection
            currentAgentId={initial?.id ?? ""}
            subAgents={form.sub_agents}
            executionMode={form.sub_agent_execution_mode}
            parentAgentIds={parentAgentIds}
            onSubAgentsChange={(subAgents) => update("sub_agents", subAgents)}
            onExecutionModeChange={(mode) => update("sub_agent_execution_mode", mode)}
          />

          {/* Tools */}
          <TagList
            label="Tools"
            tags={form.tools}
            onChange={(tools) => update("tools", tools)}
            placeholder="e.g. code-execution…"
          />

          {/* Temperature Slider */}
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <label className="text-sm font-medium text-text">Temperature</label>
              <span className="text-sm text-muted font-mono">{form.temperature.toFixed(2)}</span>
            </div>
            <input
              type="range"
              min={0}
              max={1}
              step={0.01}
              value={form.temperature}
              onChange={(e) => update("temperature", Number(e.target.value))}
              className="w-full accent-primary cursor-pointer"
            />
            <div className="flex justify-between text-xs text-muted">
              <span>Precise (0)</span>
              <span>Creative (1)</span>
            </div>
          </div>
        </div>
      </div>

      {/* Submit */}
      <div className="flex gap-3 pt-2 border-t border-border">
        <Button type="submit" disabled={isPending}>
          {isPending ? "Saving…" : initial ? "Save Changes" : "Create Agent"}
        </Button>
        <Button type="button" variant="ghost" onClick={() => window.history.back()}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
