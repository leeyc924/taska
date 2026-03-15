import { useMemo } from "react";
import { Badge } from "../ui/Badge";
import type { Step, StepExecution } from "../../types";

interface TimelineViewProps {
  steps: Step[];
  executions: StepExecution[];
  agents: Record<string, string>;
}

const BAR_COLORS: Record<string, string> = {
  done: "bg-success",
  running: "bg-primary animate-pulse",
  failed: "bg-error",
  pending: "bg-muted/40",
  cancelled: "bg-muted/40",
  skipped: "bg-muted/40",
};

function formatDuration(ms: number | null): string {
  if (ms === null) return "";
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

function parseTime(iso: string | null): number | null {
  if (!iso) return null;
  return new Date(iso).getTime();
}

interface BarInfo {
  execution: StepExecution;
  stepOrder: number;
  agentName: string;
  isSubAgent: boolean;
  startMs: number;
  endMs: number;
}

function buildBars(
  steps: Step[],
  executions: StepExecution[],
  agents: Record<string, string>,
): BarInfo[] {
  const stepMap = new Map(steps.map((s) => [s.id, s]));
  const bars: BarInfo[] = [];

  for (const exec of executions) {
    const startMs = parseTime(exec.started_at);
    if (startMs === null) continue;

    const endMs = parseTime(exec.finished_at) ?? Date.now();
    const step = stepMap.get(exec.step_id);
    const stepOrder = step?.order ?? 0;
    const agentId = step?.agent_id ?? "";
    const agentName = agents[agentId] ?? agentId.slice(0, 8);
    const isSubAgent = exec.parent_execution_id !== null;

    bars.push({
      execution: exec,
      stepOrder,
      agentName: isSubAgent ? `  sub: ${exec.id.slice(0, 6)}` : agentName,
      isSubAgent,
      startMs,
      endMs,
    });
  }

  return bars.sort((a, b) => {
    if (a.stepOrder !== b.stepOrder) return a.stepOrder - b.stepOrder;
    if (a.isSubAgent !== b.isSubAgent) return a.isSubAgent ? 1 : 0;
    return a.startMs - b.startMs;
  });
}

interface RowGroup {
  label: string;
  stepOrder: number;
  bars: BarInfo[];
}

function groupByStep(bars: BarInfo[]): RowGroup[] {
  const groups: RowGroup[] = [];
  let currentGroup: RowGroup | null = null;

  for (const bar of bars) {
    if (!bar.isSubAgent) {
      currentGroup = {
        label: bar.agentName,
        stepOrder: bar.stepOrder,
        bars: [bar],
      };
      groups.push(currentGroup);
    } else if (currentGroup) {
      currentGroup.bars.push(bar);
    } else {
      // Orphan sub-agent -- put in its own group
      groups.push({
        label: bar.agentName,
        stepOrder: bar.stepOrder,
        bars: [bar],
      });
    }
  }

  return groups;
}

export function TimelineView({ steps, executions, agents }: TimelineViewProps) {
  const bars = useMemo(
    () => buildBars(steps, executions, agents),
    [steps, executions, agents],
  );

  const groups = useMemo(() => groupByStep(bars), [bars]);

  const globalMin = useMemo(
    () => (bars.length > 0 ? Math.min(...bars.map((b) => b.startMs)) : 0),
    [bars],
  );
  const globalMax = useMemo(
    () => (bars.length > 0 ? Math.max(...bars.map((b) => b.endMs)) : 1),
    [bars],
  );
  const totalSpan = globalMax - globalMin || 1;

  if (bars.length === 0) {
    return <p className="text-sm text-muted">No execution data for timeline.</p>;
  }

  // Build all rows (parent + nested sub-agents)
  const rows: { bar: BarInfo; indent: boolean; groupLabel: string }[] = [];
  for (const group of groups) {
    for (const bar of group.bars) {
      rows.push({
        bar,
        indent: bar.isSubAgent,
        groupLabel: group.label,
      });
    }
  }

  return (
    <div className="overflow-x-auto">
      <div
        className="grid gap-y-1 min-w-[600px]"
        style={{ gridTemplateColumns: "160px 1fr" }}
      >
        {/* Header */}
        <div className="text-xs font-semibold text-muted pb-1 border-b border-border">
          Step / Agent
        </div>
        <div className="text-xs font-semibold text-muted pb-1 border-b border-border flex justify-between px-1">
          <span>{new Date(globalMin).toLocaleTimeString()}</span>
          <span>{new Date(globalMax).toLocaleTimeString()}</span>
        </div>

        {rows.map(({ bar, indent }) => {
          const leftPct = ((bar.startMs - globalMin) / totalSpan) * 100;
          const widthPct = Math.max(
            ((bar.endMs - bar.startMs) / totalSpan) * 100,
            0.5,
          );
          const colorClass =
            BAR_COLORS[bar.execution.status] ?? BAR_COLORS.pending;
          const duration = formatDuration(bar.execution.duration_ms);

          return (
            <div key={bar.execution.id} className="contents">
              {/* Label column */}
              <div
                className={`flex items-center gap-1 text-xs text-text truncate py-1 ${
                  indent ? "pl-4" : ""
                }`}
                title={bar.agentName}
              >
                {indent && (
                  <span className="text-muted text-[10px]">{"\\--"}</span>
                )}
                <span className="truncate">{bar.agentName}</span>
              </div>

              {/* Bar column */}
              <div className="relative h-7 flex items-center">
                <div
                  className={`absolute h-5 rounded ${colorClass} flex items-center gap-1 px-1.5 overflow-hidden`}
                  style={{
                    left: `${leftPct}%`,
                    width: `${widthPct}%`,
                    minWidth: "20px",
                  }}
                >
                  <Badge
                    status={bar.execution.status}
                    className="text-[9px] scale-75 origin-left"
                  />
                  {duration && (
                    <span className="text-[10px] text-white whitespace-nowrap">
                      {duration}
                    </span>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
