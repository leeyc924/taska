import { createFileRoute, Link } from "@tanstack/react-router";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useState } from "react";
import { ChevronRight, AlertCircle, Sparkles } from "lucide-react";
import { getTask } from "../../api/tasks";
import {
  getTaskWorkflow,
  listWorkflowRuns,
  generateWorkflow,
  createWorkflow,
} from "../../api/workflows";
import type { SuggestedStep } from "../../api/workflows";
import { listAgents } from "../../api/agents";
import { PipelineView } from "../../components/pipeline/PipelineView";
import { TimelineView } from "../../components/pipeline/TimelineView";
import { CostWaterfall } from "../../components/pipeline/CostWaterfall";
import { WorkflowPreview } from "../../components/pipeline/WorkflowPreview";
import { ControlButtons } from "../../components/monitoring/ControlButtons";
import { LogStream } from "../../components/monitoring/LogStream";
import { Badge } from "../../components/ui/Badge";
import { useAgentStream } from "../../hooks/useAgentStream";

export const Route = createFileRoute("/tasks/$taskId")({
  component: TaskDetailPage,
});

function TaskDetailPage() {
  const { taskId } = Route.useParams();
  const queryClient = useQueryClient();

  const { data: task, isLoading: taskLoading, error: taskError } = useQuery({
    queryKey: ["task", taskId],
    queryFn: () => getTask(taskId),
  });

  const { data: workflow, isLoading: workflowLoading } = useQuery({
    queryKey: ["task-workflow", taskId],
    queryFn: () => getTaskWorkflow(taskId),
    enabled: !!task,
    retry: false,
  });

  const { data: runs } = useQuery({
    queryKey: ["workflow-runs", workflow?.id],
    queryFn: () => listWorkflowRuns(workflow!.id),
    enabled: !!workflow,
    retry: false,
  });

  const { data: agentsData } = useQuery({
    queryKey: ["agents"],
    queryFn: () => listAgents(),
  });

  const latestRun = runs && runs.length > 0 ? runs[0] : undefined;
  const stepExecutions = latestRun?.step_executions ?? [];

  // Connect to WebSocket only when there is an active running run
  const activeRunId = latestRun?.status === "running" ? latestRun.id : null;
  const agentStream = useAgentStream(activeRunId);

  // Refetch run data when step status updates arrive via WebSocket
  useEffect(() => {
    if (agentStream.stepUpdates.length > 0 && workflow?.id) {
      queryClient.invalidateQueries({ queryKey: ["workflow-runs", workflow.id] });
    }
  }, [agentStream.stepUpdates, workflow?.id, queryClient]);

  // Build agents map: id → name
  const agentsMap: Record<string, string> = {};
  for (const agent of agentsData?.items ?? []) {
    agentsMap[agent.id] = agent.name;
  }

  const [activeTab, setActiveTab] = useState<"Pipeline" | "Timeline" | "Cost">("Pipeline");
  const [suggestedSteps, setSuggestedSteps] = useState<SuggestedStep[] | null>(null);
  const runStatus = latestRun?.status ?? "pending";

  const generateMutation = useMutation({
    mutationFn: (description: string) => generateWorkflow(description),
    onSuccess: (data) => setSuggestedSteps(data.steps),
  });

  const saveMutation = useMutation({
    mutationFn: () => {
      if (!suggestedSteps || !task) return Promise.resolve(null);
      return createWorkflow(task.id, {
        steps: suggestedSteps.map((s) => ({
          agent_id: s.agent_id,
          order: s.order,
        })),
      });
    },
    onSuccess: () => {
      setSuggestedSteps(null);
      queryClient.invalidateQueries({ queryKey: ["task-workflow", taskId] });
    },
  });

  const handleGenerate = useCallback(() => {
    if (task?.description) {
      generateMutation.mutate(task.description);
    }
  }, [task?.description, generateMutation]);

  const handleSaveWorkflow = useCallback(() => {
    saveMutation.mutate();
  }, [saveMutation]);

  function handlePause() {
    // WebSocket action — wired in a later task
    console.log("pause", latestRun?.id);
  }

  function handleStop() {
    // WebSocket action — wired in a later task
    console.log("stop", latestRun?.id);
  }

  function handleInject(message: string) {
    // WebSocket action — wired in a later task
    console.log("inject", latestRun?.id, message);
  }

  if (taskLoading) {
    return <p className="text-sm text-muted">Loading task…</p>;
  }

  if (taskError || !task) {
    return (
      <div className="flex items-center gap-2 text-error text-sm">
        <AlertCircle size={16} />
        <span>Task not found.</span>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div className="flex flex-col gap-1">
          {/* Breadcrumb */}
          <div className="flex items-center gap-1.5 text-xs text-muted">
            <Link to="/projects" className="hover:text-text transition-colors">
              Projects
            </Link>
            <ChevronRight size={12} />
            <span className="text-text font-medium truncate max-w-[400px]">
              {task.title}
            </span>
          </div>

          {/* Title row */}
          <div className="flex items-center gap-3 mt-1">
            <h2 className="text-2xl font-bold text-text">{task.title}</h2>
            <Badge status={task.status} />
          </div>

          {task.description && (
            <p className="text-sm text-muted mt-0.5">{task.description}</p>
          )}
        </div>

        {/* Control buttons (only shown when there's a run) */}
        {latestRun && (
          <div className="shrink-0">
            <ControlButtons
              runId={latestRun.id}
              status={runStatus}
              onPause={handlePause}
              onStop={handleStop}
              onInject={handleInject}
            />
          </div>
        )}
      </div>

      {/* Pipeline / Timeline / Cost section */}
      <div className="bg-surface border border-border rounded-lg p-4 flex flex-col gap-3">
        <div className="flex items-center justify-between">
          {/* Tab bar */}
          <div className="flex gap-1">
            {(["Pipeline", "Timeline", "Cost"] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                onClick={() => setActiveTab(tab)}
                className={`px-3 py-1 text-sm font-medium rounded transition-colors ${
                  activeTab === tab
                    ? "bg-primary text-white"
                    : "text-muted hover:text-text hover:bg-border/40"
                }`}
              >
                {tab}
              </button>
            ))}
          </div>
          {latestRun && (
            <span className="text-xs text-muted">
              Run #{latestRun.run_number}
            </span>
          )}
        </div>

        {workflowLoading ? (
          <p className="text-xs text-muted">Loading pipeline…</p>
        ) : workflow ? (
          <>
            {activeTab === "Pipeline" && (
              <PipelineView
                steps={workflow.steps}
                executions={stepExecutions}
                agents={agentsMap}
              />
            )}
            {activeTab === "Timeline" && (
              <TimelineView
                steps={workflow.steps}
                executions={stepExecutions}
                agents={agentsMap}
              />
            )}
            {activeTab === "Cost" && (
              <CostWaterfall
                executions={stepExecutions}
                agents={agentsMap}
              />
            )}
          </>
        ) : (
          <div className="flex flex-col gap-3">
            <p className="text-xs text-muted">No workflow configured for this task.</p>

            {/* Generate Workflow button - only when task has a description and no preview yet */}
            {task.description && !suggestedSteps && (
              <button
                type="button"
                onClick={handleGenerate}
                disabled={generateMutation.isPending}
                className="self-start flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded bg-accent text-white hover:bg-accent/90 transition-colors disabled:opacity-50"
              >
                <Sparkles size={14} />
                {generateMutation.isPending ? "Generating..." : "Generate Workflow"}
              </button>
            )}

            {generateMutation.isError && (
              <p className="text-xs text-error">
                Failed to generate workflow. Please try again.
              </p>
            )}

            {/* Show generated workflow preview */}
            {suggestedSteps && (
              <WorkflowPreview
                steps={suggestedSteps}
                agents={agentsMap}
                onSave={handleSaveWorkflow}
                saving={saveMutation.isPending}
              />
            )}
          </div>
        )}
      </div>

      {/* Log stream */}
      <div className="flex flex-col gap-2">
        <h3 className="text-sm font-semibold text-text">Logs</h3>
        <LogStream messages={agentStream.messages} />
      </div>
    </div>
  );
}
