import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { getAgent, updateAgent } from "../../api/agents";
import { saveSubAgents } from "../../api/sub-agents";
import { AgentForm } from "../../components/agent-builder/AgentForm";
import type { AgentFormData } from "../../components/agent-builder/AgentForm";

export const Route = createFileRoute("/agents/$agentId")({
  component: EditAgentPage,
});

function EditAgentPage() {
  const { agentId } = Route.useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data: agent, isLoading } = useQuery({
    queryKey: ["agent", agentId],
    queryFn: () => getAgent(agentId),
  });

  const updateMutation = useMutation({
    mutationFn: async (data: AgentFormData) => {
      await updateAgent(agentId, {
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
      const originalSubAgents = agent?.sub_agents ?? [];
      await saveSubAgents(agentId, originalSubAgents, data.sub_agents);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["agents"] });
      queryClient.invalidateQueries({ queryKey: ["agent", agentId] });
      navigate({ to: "/agents" });
    },
  });

  if (isLoading) {
    return <p className="text-muted text-sm">Loading agent…</p>;
  }

  if (!agent) {
    return <p className="text-error text-sm">Agent not found.</p>;
  }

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
          <h2 className="text-2xl font-bold text-text">Edit Agent</h2>
          <p className="text-muted mt-0.5 text-sm">{agent.name}</p>
        </div>
      </div>

      {updateMutation.isError && (
        <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-sm text-error">
          {updateMutation.error?.message ?? "Failed to update agent"}
        </div>
      )}

      <div className="bg-surface border border-border rounded-xl p-6">
        <AgentForm
          initial={agent}
          onSubmit={(data) => updateMutation.mutate(data)}
          isPending={updateMutation.isPending}
        />
      </div>
    </div>
  );
}
