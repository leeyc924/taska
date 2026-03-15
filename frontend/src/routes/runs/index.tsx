import { createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { listRuns } from "../../api/workflows";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";

export const Route = createFileRoute("/runs/")({
  component: RunsPage,
});

function RunsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["runs"],
    queryFn: () => listRuns({ limit: 50 }),
  });

  const runs = data?.items ?? [];

  return (
    <div className="flex flex-col gap-6 max-w-4xl">
      <div>
        <h2 className="text-2xl font-bold text-text">Runs</h2>
        <p className="text-muted mt-1">{data?.total ?? 0} runs total</p>
      </div>

      {isLoading ? (
        <p className="text-muted text-sm">Loading…</p>
      ) : runs.length === 0 ? (
        <Card className="text-center py-12">
          <p className="text-muted">No workflow runs yet.</p>
        </Card>
      ) : (
        <Card className="p-0 overflow-hidden">
          <div className="px-5">
            {runs.map((run) => {
              const duration =
                run.started_at && run.finished_at
                  ? Math.round(
                      (new Date(run.finished_at).getTime() -
                        new Date(run.started_at).getTime()) /
                        1000
                    )
                  : null;
              return (
                <div
                  key={run.id}
                  className="flex items-center justify-between py-3 border-b border-border last:border-0"
                >
                  <div className="flex items-center gap-3">
                    <Badge status={run.status} />
                    <span className="text-sm font-medium text-text">Run #{run.run_number}</span>
                    <span className="text-xs text-muted font-mono">
                      {run.workflow_id.slice(0, 8)}…
                    </span>
                  </div>
                  <div className="flex items-center gap-4 text-xs text-muted">
                    {duration !== null && <span>{duration}s</span>}
                    <span>{new Date(run.created_at).toLocaleString()}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </Card>
      )}
    </div>
  );
}
