import { Badge } from "../ui/Badge";
import type { WorkflowRun } from "../../types";

interface RunHistorySectionProps {
  readonly runs: readonly WorkflowRun[];
}

const MAX_DISPLAY = 10;

export function formatDuration(startedAt: string | null, finishedAt: string | null): string {
  if (!startedAt || !finishedAt) return "";
  const ms = new Date(finishedAt).getTime() - new Date(startedAt).getTime();
  const seconds = Math.floor(ms / 1000);
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  if (minutes > 0) return `${minutes}m ${remainingSeconds}s`;
  return `${remainingSeconds}s`;
}

export function RunHistorySection({ runs }: RunHistorySectionProps) {
  if (runs.length === 0) {
    return <div className="text-sm text-muted">실행 기록이 없습니다</div>;
  }

  const displayed = runs.slice(0, MAX_DISPLAY);

  return (
    <div className="flex flex-col gap-2">
      <h3 className="text-sm font-semibold text-text">실행 기록</h3>
      <div className="flex flex-col gap-1.5">
        {displayed.map((run) => (
          <div
            key={run.id}
            className="flex items-center justify-between px-3 py-2 bg-base border border-border rounded text-sm"
          >
            <div className="flex items-center gap-2">
              <span className="font-medium text-text">Run #{run.run_number}</span>
              <Badge status={run.status} />
            </div>
            <div className="flex items-center gap-2 text-xs text-muted">
              {run.started_at && run.finished_at && (
                <span>{formatDuration(run.started_at, run.finished_at)}</span>
              )}
              <span>{new Date(run.created_at).toLocaleDateString()}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
