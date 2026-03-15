import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { createAgent } from "../../api/agents";
import { saveSubAgents } from "../../api/sub-agents";
import { AgentForm } from "../../components/agent-builder/AgentForm";
import type { AgentFormData } from "../../components/agent-builder/AgentForm";

export const Route = createFileRoute("/agents/new")({
  component: NewAgentPage,
});

function NewAgentPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const createMutation = useMutation({
    mutationFn: async (data: AgentFormData) => {
      const newAgent = await createAgent({
        name: data.name,
        model: data.model,
        system_prompt: data.system_prompt,
        max_tokens: data.max_tokens,
        can_spawn_sub: data.can_spawn_sub,
        temperature: data.temperature,
        mcp_servers: data.mcp_servers,
        skills: data.skills,
        tools: data.tools,
        sub_agent_execution_mode: data.sub_agent_execution_mode,
      });
      if (data.sub_agents.length > 0) {
        await saveSubAgents(newAgent.id, [], data.sub_agents);
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["agents"] });
      navigate({ to: "/agents" });
    },
  });

  return (
    <div className="flex flex-col gap-6 max-w-4xl">
      <div className="flex items-center gap-4">
        <button
          onClick={() => navigate({ to: "/agents" })}
          className="text-muted hover:text-text transition-colors cursor-pointer"
        >
          <ArrowLeft size={20} />
        </button>
        <div>
          <h2 className="text-2xl font-bold text-text">New Agent</h2>
          <p className="text-muted mt-0.5 text-sm">Configure a new AI agent</p>
        </div>
      </div>

      {createMutation.isError && (
        <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-sm text-error">
          {createMutation.error?.message ?? "Failed to create agent"}
        </div>
      )}

      <div className="bg-surface border border-border rounded-xl p-6">
        <AgentForm
          onSubmit={(data) => createMutation.mutate(data)}
          isPending={createMutation.isPending}
        />
      </div>
    </div>
  );
}
