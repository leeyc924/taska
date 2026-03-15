import { useState } from "react";
import { Clock, Coins, FileText, ThumbsDown, ThumbsUp, Zap } from "lucide-react";
import { Badge } from "../ui/Badge";
import type { Step, StepExecution } from "../../types";
import { scoreExecution } from "../../api/workflows";

interface StepCardProps {
  step: Step;
  execution?: StepExecution;
  agentName: string;
}

const borderByStatus: Record<string, string> = {
  done: "border-success",
  running: "border-primary",
  pending: "border-border opacity-50",
  failed: "border-error",
  cancelled: "border-border opacity-50",
  skipped: "border-border opacity-50",
};

function formatDuration(ms: number | null): string {
  if (ms === null) return "\u2013";
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

const REASON_LABELS: Record<string, string> = {
  simple_prompt: "simple",
  moderate_complexity: "moderate",
  complex_reasoning: "complex",
};

function formatRouting(decision: StepExecution["routing_decision"]): string | null {
  if (!decision) return null;
  const shortModel = decision.model.replace("claude-", "").replace("-4-6", "").replace("-4-5", "");
  const reason = REASON_LABELS[decision.reason] ?? decision.reason;
  return `${shortModel} (${reason})`;
}

function formatTokens(usage: StepExecution["token_usage"]): string {
  const total = (usage.input_tokens ?? 0) + (usage.output_tokens ?? 0);
  if (total === 0) return "\u2013";
  return `${total.toLocaleString()} tok`;
}

function formatScore(score: number): string {
  return `${Math.round(score * 100)}%`;
}

export function StepCard({ step, execution, agentName }: StepCardProps) {
  const status = execution?.status ?? "pending";
  const borderClass = borderByStatus[status] ?? "border-border opacity-50";
  const isRunning = status === "running";

  const [localScore, setLocalScore] = useState<number | null>(null);
  const displayScore = localScore ?? execution?.quality_score ?? null;

  const handleScore = async (value: number) => {
    if (!execution) return;
    try {
      await scoreExecution(execution.id, value);
      setLocalScore(value);
    } catch {
      // Error handled silently; UI stays unchanged
    }
  };

  return (
    <div
      className={`bg-surface border rounded-lg p-3 min-w-[160px] max-w-[200px] flex flex-col gap-2 ${borderClass}`}
    >
      {/* Step number + agent name */}
      <div className="flex items-center justify-between gap-1">
        <span className="text-xs font-semibold text-muted">#{step.order}</span>
        <Badge
          status={status}
          className={isRunning ? "animate-pulse" : ""}
        />
      </div>

      <p className="text-sm font-medium text-text truncate" title={agentName}>
        {agentName}
      </p>

      {/* Metrics */}
      {execution && (
        <div className="flex flex-col gap-1 mt-1">
          <div className="flex items-center gap-1 text-xs text-muted">
            <Clock size={10} />
            <span>{formatDuration(execution.duration_ms)}</span>
          </div>
          <div className="flex items-center gap-1 text-xs text-muted">
            <Coins size={10} />
            <span>{formatTokens(execution.token_usage)}</span>
          </div>
          {execution.artifacts.length > 0 && (
            <div className="flex items-center gap-1 text-xs text-primary">
              <FileText size={10} />
              <span>{execution.artifacts.length} artifact{execution.artifacts.length !== 1 ? "s" : ""}</span>
            </div>
          )}
          {(() => {
            const routingLabel = formatRouting(execution.routing_decision);
            return routingLabel ? (
              <div className="flex items-center gap-1 text-xs text-warning">
                <Zap size={10} />
                <span>{routingLabel}</span>
              </div>
            ) : null;
          })()}
          {execution.error && (
            <p className="text-xs text-error truncate" title={execution.error}>
              {execution.error}
            </p>
          )}

          {/* Scoring controls */}
          <div className="flex items-center gap-1 mt-1">
            <button
              type="button"
              onClick={() => handleScore(1.0)}
              className={`p-0.5 rounded hover:bg-success/20 transition-colors ${
                displayScore !== null && displayScore >= 0.5
                  ? "text-success"
                  : "text-muted"
              }`}
              title="Thumbs up"
              aria-label="Score thumbs up"
            >
              <ThumbsUp size={12} />
            </button>
            <button
              type="button"
              onClick={() => handleScore(0.0)}
              className={`p-0.5 rounded hover:bg-error/20 transition-colors ${
                displayScore !== null && displayScore < 0.5
                  ? "text-error"
                  : "text-muted"
              }`}
              title="Thumbs down"
              aria-label="Score thumbs down"
            >
              <ThumbsDown size={12} />
            </button>
            {displayScore !== null && (
              <span className="text-xs font-medium text-primary ml-1">
                {formatScore(displayScore)}
              </span>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
