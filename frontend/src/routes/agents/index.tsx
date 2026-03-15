import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, Bot, Trash2, Pencil } from "lucide-react";
import { listAgents, deleteAgent } from "../../api/agents";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";

export const Route = createFileRoute("/agents/")({
  component: AgentsPage,
});

function AgentsPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["agents"],
    queryFn: listAgents,
  });

  const deleteMutation = useMutation({
    mutationFn: deleteAgent,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["agents"] });
    },
  });

  const agents = data?.items ?? [];

  return (
    <div className="flex flex-col gap-6 max-w-5xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-text">Agents</h2>
          <p className="text-muted mt-1">{data?.total ?? 0} agents configured</p>
        </div>
        <Button onClick={() => navigate({ to: "/agents/new" })}>
          <Plus size={16} /> New Agent
        </Button>
      </div>

      {isLoading ? (
        <p className="text-muted text-sm">Loading…</p>
      ) : agents.length === 0 ? (
        <Card className="text-center py-12">
          <Bot size={40} className="mx-auto text-muted mb-3" />
          <p className="text-muted">No agents yet.</p>
          <Link to="/agents/new" className="text-primary hover:underline text-sm mt-1 inline-block">
            Create your first agent
          </Link>
        </Card>
      ) : (
        <div className="grid grid-cols-3 gap-4">
          {agents.map((agent) => (
            <Card key={agent.id} className="flex flex-col gap-3">
              <div className="flex items-start gap-3">
                <div className="p-2 rounded-lg bg-[#EEF2FF] text-primary shrink-0">
                  <Bot size={18} />
                </div>
                <div className="flex-1 min-w-0">
                  <h3 className="font-semibold text-text truncate">{agent.name}</h3>
                  <p className="text-xs text-muted mt-0.5">{agent.model}</p>
                </div>
              </div>

              {agent.system_prompt && (
                <p className="text-xs text-muted line-clamp-2 border-t border-border pt-2">
                  {agent.system_prompt}
                </p>
              )}

              <div className="flex flex-wrap gap-1">
                {agent.skills.slice(0, 3).map((skill) => (
                  <span
                    key={skill}
                    className="text-xs bg-[#EEF2FF] text-primary px-2 py-0.5 rounded-full"
                  >
                    {skill}
                  </span>
                ))}
                {agent.skills.length > 3 && (
                  <span className="text-xs text-muted px-1">+{agent.skills.length - 3}</span>
                )}
              </div>

              <div className="flex items-center justify-between mt-auto pt-2 border-t border-border">
                <span className="text-xs text-muted">
                  T={agent.temperature.toFixed(1)} · {agent.max_tokens.toLocaleString()} tokens
                </span>
                <div className="flex items-center gap-1">
                  <Link
                    to="/agents/$agentId"
                    params={{ agentId: agent.id }}
                    className="text-muted hover:text-primary cursor-pointer transition-colors p-1"
                    title="Edit"
                  >
                    <Pencil size={14} />
                  </Link>
                  <button
                    onClick={() => deleteMutation.mutate(agent.id)}
                    className="text-muted hover:text-error cursor-pointer transition-colors p-1"
                    title="Delete"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
