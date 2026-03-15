import { useMemo } from "react";
import type { StepExecution } from "../../types";

interface CostWaterfallProps {
  executions: StepExecution[];
  agents: Record<string, string>;
}

interface BarData {
  id: string;
  label: string;
  inputTokens: number;
  outputTokens: number;
  total: number;
}

function buildBarData(
  executions: StepExecution[],
  agents: Record<string, string>,
): BarData[] {
  // Only top-level executions (no sub-agents) for the bars
  return executions
    .filter((e) => e.parent_execution_id === null)
    .map((exec) => {
      const inputTokens = exec.token_usage.input_tokens ?? 0;
      const outputTokens = exec.token_usage.output_tokens ?? 0;
      // Find agent name from step_id -- we don't have step->agent mapping here,
      // so we use the execution id as a fallback label
      const label = Object.values(agents).length > 0
        ? `Step ${exec.step_id.slice(0, 6)}`
        : exec.step_id.slice(0, 8);

      return {
        id: exec.id,
        label,
        inputTokens,
        outputTokens,
        total: inputTokens + outputTokens,
      };
    });
}

export function CostWaterfall({ executions, agents }: CostWaterfallProps) {
  const bars = useMemo(
    () => buildBarData(executions, agents),
    [executions, agents],
  );

  const grandTotal = useMemo(
    () => bars.reduce((sum, b) => sum + b.total, 0),
    [bars],
  );

  const maxTokens = useMemo(
    () => Math.max(...bars.map((b) => b.total), 1),
    [bars],
  );

  if (bars.length === 0) {
    return <p className="text-sm text-muted">No token usage data available.</p>;
  }

  return (
    <div className="flex flex-col gap-4">
      {/* Total header */}
      <div className="flex items-baseline gap-2">
        <span className="text-sm font-semibold text-text">Total Tokens</span>
        <span className="text-lg font-bold text-primary">
          {grandTotal.toLocaleString()}
        </span>
      </div>

      {/* Bars */}
      <div className="flex flex-col gap-3">
        {bars.map((bar) => {
          const pctOfMax = (bar.total / maxTokens) * 100;
          const inputPct = bar.total > 0 ? (bar.inputTokens / bar.total) * 100 : 0;

          return (
            <div key={bar.id} className="flex flex-col gap-1">
              {/* Label row */}
              <div className="flex items-center justify-between text-xs">
                <span className="text-text font-medium truncate" title={bar.label}>
                  {bar.label}
                </span>
                <span className="text-muted whitespace-nowrap ml-2">
                  {bar.total.toLocaleString()} tok
                </span>
              </div>

              {/* Stacked bar */}
              <div className="h-6 bg-border/30 rounded overflow-hidden">
                <div
                  className="h-full flex rounded"
                  style={{ width: `${Math.max(pctOfMax, 2)}%` }}
                >
                  {/* Input tokens - lighter */}
                  <div
                    className="bg-primary/50 h-full"
                    style={{ width: `${inputPct}%` }}
                    title={`Input: ${bar.inputTokens.toLocaleString()}`}
                  />
                  {/* Output tokens - darker */}
                  <div
                    className="bg-primary h-full"
                    style={{ width: `${100 - inputPct}%` }}
                    title={`Output: ${bar.outputTokens.toLocaleString()}`}
                  />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Legend */}
      <div className="flex items-center gap-4 text-xs text-muted">
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded bg-primary/50" />
          <span>Input tokens</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded bg-primary" />
          <span>Output tokens</span>
        </div>
      </div>
    </div>
  );
}
