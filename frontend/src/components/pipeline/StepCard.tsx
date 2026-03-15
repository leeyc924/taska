import { Clock, Coins, FileText } from "lucide-react";
import { Badge } from "../ui/Badge";
import type { Step, StepExecution } from "../../types";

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
  if (ms === null) return "–";
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

function formatTokens(usage: StepExecution["token_usage"]): string {
  const total = (usage.input_tokens ?? 0) + (usage.output_tokens ?? 0);
  if (total === 0) return "–";
  return `${total.toLocaleString()} tok`;
}

export function StepCard({ step, execution, agentName }: StepCardProps) {
  const status = execution?.status ?? "pending";
  const borderClass = borderByStatus[status] ?? "border-border opacity-50";
  const isRunning = status === "running";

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
          {execution.error && (
            <p className="text-xs text-error truncate" title={execution.error}>
              {execution.error}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
