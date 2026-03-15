import { StepCard } from "./StepCard";
import { SubAgentTree } from "./SubAgentTree";
import type { Step, StepExecution } from "../../types";

interface PipelineViewProps {
  steps: Step[];
  executions: StepExecution[];
  agents: Record<string, string>;
}

function getExecutionForStep(stepId: string, executions: StepExecution[]): StepExecution | undefined {
  return executions.find((e) => e.step_id === stepId && e.parent_execution_id === null);
}

function getSubAgentExecutions(parentId: string, executions: StepExecution[]): StepExecution[] {
  return executions.filter((e) => e.parent_execution_id === parentId);
}

function arrowColor(prevExecution?: StepExecution): string {
  return prevExecution?.status === "done" ? "text-success" : "text-muted";
}

export function PipelineView({ steps, executions, agents }: PipelineViewProps) {
  const sorted = [...steps].sort((a, b) => a.order - b.order);

  if (sorted.length === 0) {
    return (
      <p className="text-sm text-muted">No pipeline steps defined.</p>
    );
  }

  return (
    <div className="overflow-x-auto pb-2">
      <div className="flex items-start gap-0 min-w-max">
        {sorted.map((step, idx) => {
          const execution = getExecutionForStep(step.id, executions);
          const agentName = agents[step.agent_id] ?? step.agent_id.slice(0, 8);
          const prevExecution = idx > 0
            ? getExecutionForStep(sorted[idx - 1].id, executions)
            : undefined;

          const showSubAgents =
            execution &&
            (execution.status === "running" || execution.status === "done");
          const subAgents = execution
            ? getSubAgentExecutions(execution.id, executions)
            : [];

          return (
            <div key={step.id} className="flex items-start">
              {/* Arrow between steps */}
              {idx > 0 && (
                <div
                  className={`w-8 flex items-center justify-center pt-4 text-lg font-bold ${arrowColor(prevExecution)}`}
                >
                  →
                </div>
              )}

              {/* Step column: card + sub-agent tree */}
              <div className="flex flex-col items-start">
                <StepCard
                  step={step}
                  execution={execution}
                  agentName={agentName}
                />
                {showSubAgents && subAgents.length > 0 && (
                  <SubAgentTree executions={subAgents} />
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
