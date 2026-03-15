import { useState, useCallback } from "react";
import { ChevronLeft, ChevronRight, Play } from "lucide-react";
import { Badge } from "../ui/Badge";
import { ContextDiffPanel } from "./ContextDiffPanel";
import { runFromStep } from "../../api/workflows";
import type { WorkflowRun, Step } from "../../types";

interface ReplayViewProps {
  run: WorkflowRun;
  steps: Step[];
  agents: Record<string, string>;
  onReplayStarted?: (newRun: WorkflowRun) => void;
}

export function ReplayView({ run, steps, agents, onReplayStarted }: ReplayViewProps) {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isReplaying, setIsReplaying] = useState(false);
  const [replayError, setReplayError] = useState<string | null>(null);

  const sortedSteps = [...steps].sort((a, b) => a.order - b.order);
  const executions = run.step_executions;

  const currentStep = sortedSteps[currentIndex];
  const currentExecution = currentStep
    ? executions.find((e) => e.step_id === currentStep.id && e.parent_execution_id === null)
    : undefined;

  const hasPrev = currentIndex > 0;
  const hasNext = currentIndex < sortedSteps.length - 1;

  const handlePrev = useCallback(() => {
    if (hasPrev) setCurrentIndex((i) => i - 1);
  }, [hasPrev]);

  const handleNext = useCallback(() => {
    if (hasNext) setCurrentIndex((i) => i + 1);
  }, [hasNext]);

  const handleRerunFromHere = useCallback(async () => {
    if (!currentStep) return;
    setIsReplaying(true);
    setReplayError(null);
    try {
      const contextSnapshot = (run.context ?? {}) as Record<string, unknown>;
      const newRun = await runFromStep(run.workflow_id, currentStep.order, contextSnapshot);
      onReplayStarted?.(newRun);
    } catch (err) {
      setReplayError(err instanceof Error ? err.message : "Failed to start replay");
    } finally {
      setIsReplaying(false);
    }
  }, [currentStep, run.context, run.workflow_id, onReplayStarted]);

  if (sortedSteps.length === 0) {
    return <p className="text-sm text-muted">No steps to replay.</p>;
  }

  const agentName = currentStep
    ? agents[currentStep.agent_id] ?? currentStep.agent_id.slice(0, 8)
    : "Unknown";

  const outputSummary = currentExecution?.output_context
    ? Object.keys(currentExecution.output_context).length > 0
      ? `${Object.keys(currentExecution.output_context).length} key(s) in output`
      : "Empty output"
    : "No output";

  return (
    <div className="flex flex-col gap-4">
      {/* Navigation header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <button
            onClick={handlePrev}
            disabled={!hasPrev}
            className="p-1 rounded hover:bg-surface disabled:opacity-30 disabled:cursor-not-allowed"
            aria-label="Previous step"
          >
            <ChevronLeft size={18} />
          </button>
          <span className="text-sm font-medium text-text">
            Step {currentIndex + 1} / {sortedSteps.length}
          </span>
          <button
            onClick={handleNext}
            disabled={!hasNext}
            className="p-1 rounded hover:bg-surface disabled:opacity-30 disabled:cursor-not-allowed"
            aria-label="Next step"
          >
            <ChevronRight size={18} />
          </button>
        </div>

        <button
          onClick={handleRerunFromHere}
          disabled={isReplaying}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <Play size={12} />
          {isReplaying ? "Starting..." : "Re-run from here"}
        </button>
      </div>

      {replayError && (
        <p className="text-xs text-error">{replayError}</p>
      )}

      {/* Step detail */}
      <div className="bg-surface border border-border rounded-lg p-4 flex flex-col gap-3">
        <div className="flex items-center gap-3">
          {currentExecution && <Badge status={currentExecution.status} />}
          <span className="text-sm font-semibold text-text">{agentName}</span>
          <span className="text-xs text-muted">Order: {currentStep?.order}</span>
        </div>

        {/* Output summary */}
        <div className="text-xs text-muted">{outputSummary}</div>

        {/* Context diff */}
        {currentExecution && (
          <ContextDiffPanel
            inputContext={currentExecution.input_context}
            outputContext={currentExecution.output_context}
          />
        )}
      </div>
    </div>
  );
}
