import { createFileRoute, Link } from "@tanstack/react-router";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useState } from "react";
import { ChevronRight, AlertCircle } from "lucide-react";
import { getTask, updateTask } from "../../api/tasks";
import {
  getTaskWorkflow,
  listWorkflowRuns,
  generateWorkflow,
  createWorkflow,
  updateWorkflow,
  runWorkflow,
} from "../../api/workflows";
import { listAgents } from "../../api/agents";
import { PipelineView } from "../../components/pipeline/PipelineView";
import { TimelineView } from "../../components/pipeline/TimelineView";
import { CostWaterfall } from "../../components/pipeline/CostWaterfall";
import { ControlButtons } from "../../components/monitoring/ControlButtons";
import { LogStream } from "../../components/monitoring/LogStream";
import { TaskInfoSection } from "../../components/task-detail/TaskInfoSection";
import { WorkflowEditor } from "../../components/task-detail/WorkflowEditor";
import { RunHistorySection } from "../../components/task-detail/RunHistorySection";
import { useAgentStream } from "../../hooks/useAgentStream";
import { useToast } from "../../hooks/useToast";
import { ToastContainer } from "../../components/ui/Toast";

export const Route = createFileRoute("/tasks/$taskId")({
  component: TaskDetailPageWrapper,
});

function TaskDetailPageWrapper() {
  const { taskId } = Route.useParams();
  return <TaskDetailPage taskId={taskId} />;
}

export function TaskDetailPage({ taskId }: { taskId: string }) {
  const queryClient = useQueryClient();
  const { toasts, addToast, removeToast } = useToast();

  // --- Queries ---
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

  const agents = agentsData?.items ?? [];
  const agentsMap: Record<string, string> = {};
  for (const agent of agents) {
    agentsMap[agent.id] = agent.name;
  }

  const latestRun = runs && runs.length > 0 ? runs[0] : undefined;
  const stepExecutions = latestRun?.step_executions ?? [];
  const runStatus = latestRun?.status ?? "pending";
  const isRunning = runStatus === "running";

  // --- WebSocket ---
  const activeRunId = isRunning ? latestRun!.id : null;
  const agentStream = useAgentStream(activeRunId);

  useEffect(() => {
    if (agentStream.stepUpdates.length > 0 && workflow?.id) {
      queryClient.invalidateQueries({ queryKey: ["workflow-runs", workflow.id] });
    }
  }, [agentStream.stepUpdates, workflow?.id, queryClient]);

  // --- Mutations ---
  const updateTaskMutation = useMutation({
    mutationFn: (data: { title: string; description: string | null }) =>
      updateTask(taskId, data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["task", taskId] }),
    onError: () => addToast("error", "Task 수정에 실패했습니다"),
  });

  const generateMutation = useMutation({
    mutationFn: (description: string) => generateWorkflow(description),
    onSuccess: (data) => {
      if (!task) return;
      createWorkflowMutation.mutate({
        taskId: task.id,
        steps: data.steps.map((s) => ({ agent_id: s.agent_id, order: s.order })),
      });
    },
    onError: () => addToast("error", "워크플로우 생성에 실패했습니다"),
  });

  const createWorkflowMutation = useMutation({
    mutationFn: (params: { taskId: string; steps: Array<{ agent_id: string; order: number }> }) =>
      createWorkflow(params.taskId, { steps: params.steps }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["task-workflow", taskId] });
      addToast("success", "워크플로우가 생성되었습니다");
    },
    onError: () => addToast("error", "워크플로우 저장에 실패했습니다"),
  });

  const updateWorkflowMutation = useMutation({
    mutationFn: (steps: Array<{ agent_id: string; order: number }>) => {
      if (!workflow) return Promise.resolve(null);
      return updateWorkflow(workflow.id, { steps });
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["task-workflow", taskId] }),
    onError: () => addToast("error", "워크플로우 수정에 실패했습니다"),
  });

  const runWorkflowMutation = useMutation({
    mutationFn: () => {
      if (!workflow) return Promise.resolve(null);
      return runWorkflow(workflow.id);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["workflow-runs", workflow?.id] });
      queryClient.invalidateQueries({ queryKey: ["task", taskId] });
    },
    onError: (error: Error) => {
      const message = error.message.includes("409")
        ? "이미 실행 중입니다"
        : "워크플로우 실행에 실패했습니다";
      addToast("error", message);
    },
  });

  // --- Handlers ---
  const handleTaskUpdate = useCallback(
    (data: { title: string; description: string | null }) => updateTaskMutation.mutate(data),
    [updateTaskMutation],
  );

  const handleGenerate = useCallback(() => {
    if (task?.description) generateMutation.mutate(task.description);
  }, [task?.description, generateMutation]);

  const handleUpdateSteps = useCallback(
    (steps: Array<{ agent_id: string; order: number }>) => updateWorkflowMutation.mutate(steps),
    [updateWorkflowMutation],
  );

  const handleAddAgent = useCallback(
    (agentId: string) => {
      if (!workflow) return;
      const maxOrder = workflow.steps.reduce((max, s) => Math.max(max, s.order), 0);
      const newSteps = [
        ...workflow.steps.map((s) => ({ agent_id: s.agent_id, order: s.order })),
        { agent_id: agentId, order: maxOrder + 1 },
      ];
      updateWorkflowMutation.mutate(newSteps);
    },
    [workflow, updateWorkflowMutation],
  );

  const handleRun = useCallback(() => runWorkflowMutation.mutate(), [runWorkflowMutation]);

  function handlePause() { console.log("pause", latestRun?.id); }
  function handleStop() { console.log("stop", latestRun?.id); }
  function handleInject(message: string) { console.log("inject", latestRun?.id, message); }

  const [activeTab, setActiveTab] = useState<"Pipeline" | "Timeline" | "Cost">("Pipeline");

  // --- Loading / Error ---
  if (taskLoading) {
    return <p className="text-sm text-muted" data-testid="loading">Loading task…</p>;
  }

  if (taskError || !task) {
    return (
      <div className="flex items-center gap-2 text-error text-sm" data-testid="error">
        <AlertCircle size={16} />
        <span>Task not found.</span>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      {/* Breadcrumb */}
      <div className="flex items-center gap-1.5 text-xs text-muted">
        <Link to="/projects/$projectId" params={{ projectId: task.project_id }}
          className="hover:text-text transition-colors">
          프로젝트
        </Link>
        <ChevronRight size={12} />
        <span className="text-text font-medium truncate max-w-[400px]">{task.title}</span>
      </div>

      {/* 2-column responsive */}
      <div className="grid grid-cols-1 gap-6" style={{ gridTemplateColumns: "1fr" }}
        data-testid="page-grid">
        <style>{`@media (min-width: 769px) { [data-testid="page-grid"] { grid-template-columns: 1fr 1fr !important; } }`}</style>

        {/* Left column */}
        <div className="flex flex-col gap-6">
          <TaskInfoSection task={task} onUpdate={handleTaskUpdate} />

          <div className="bg-surface border border-border rounded-lg p-4 flex flex-col gap-3">
            <div className="flex items-center justify-between">
              <div className="flex gap-1">
                {(["Pipeline", "Timeline", "Cost"] as const).map((tab) => (
                  <button key={tab} type="button" onClick={() => setActiveTab(tab)}
                    className={`px-3 py-1 text-sm font-medium rounded transition-colors ${
                      activeTab === tab ? "bg-primary text-white" : "text-muted hover:text-text hover:bg-border/40"
                    }`}>
                    {tab}
                  </button>
                ))}
              </div>
              {latestRun && <span className="text-xs text-muted">Run #{latestRun.run_number}</span>}
            </div>

            {workflowLoading ? (
              <p className="text-xs text-muted">Loading pipeline…</p>
            ) : workflow ? (
              <>
                {activeTab === "Pipeline" && <PipelineView steps={workflow.steps} executions={stepExecutions} agents={agentsMap} />}
                {activeTab === "Timeline" && <TimelineView steps={workflow.steps} executions={stepExecutions} agents={agentsMap} />}
                {activeTab === "Cost" && <CostWaterfall executions={stepExecutions} agents={agentsMap} />}
              </>
            ) : (
              <p className="text-xs text-muted">No workflow configured.</p>
            )}
          </div>

          {latestRun && (
            <ControlButtons runId={latestRun.id} status={runStatus}
              onPause={handlePause} onStop={handleStop} onInject={handleInject} />
          )}

          <div className="flex flex-col gap-2">
            <h3 className="text-sm font-semibold text-text">Logs</h3>
            <LogStream messages={agentStream.messages} />
          </div>
        </div>

        {/* Right column */}
        <div className="flex flex-col gap-6">
          <WorkflowEditor
            workflow={workflow ?? null} agents={agents}
            taskDescription={task.description} isRunning={isRunning}
            isGenerating={generateMutation.isPending || createWorkflowMutation.isPending}
            onGenerate={handleGenerate} onUpdateSteps={handleUpdateSteps}
            onAddAgent={handleAddAgent} onRun={handleRun}
          />
          {runs && <RunHistorySection runs={runs} />}
        </div>
      </div>

      <ToastContainer toasts={toasts} onRemove={removeToast} />
    </div>
  );
}
