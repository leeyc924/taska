import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { listRuns } from "../../api/workflows";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import type { WorkflowRun } from "../../types";

export const Route = createFileRoute("/runs/")({
  component: RunsPage,
});

function formatDuration(run: WorkflowRun): string | null {
  if (!run.started_at || !run.finished_at) return null;
  const ms =
    new Date(run.finished_at).getTime() - new Date(run.started_at).getTime();
  if (ms < 1000) return `${ms}ms`;
  const seconds = Math.round(ms / 1000);
  if (seconds < 60) return `${seconds}s`;
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  return `${minutes}m ${remainingSeconds}s`;
}

function stepsProgress(run: WorkflowRun): string {
  const total = run.step_executions.length;
  const done = run.step_executions.filter(
    (se) => se.status === "done" || se.status === "skipped"
  ).length;
  return `${done}/${total}`;
}

function totalTokens(run: WorkflowRun): {
  input: number;
  output: number;
} {
  let input = 0;
  let output = 0;
  for (const se of run.step_executions) {
    input += se.token_usage?.input_tokens ?? 0;
    output += se.token_usage?.output_tokens ?? 0;
  }
  return { input, output };
}

function RunsPage() {
  const [page, setPage] = useState(1);
  const limit = 20;
  const navigate = useNavigate();

  const { data, isLoading } = useQuery({
    queryKey: ["runs", page],
    queryFn: () => listRuns({ page, limit }),
  });

  const runs = data?.items ?? [];
  const total = data?.total ?? 0;
  const totalPages = Math.ceil(total / limit);

  return (
    <div className="flex flex-col gap-6 max-w-5xl">
      <div>
        <h2 className="text-2xl font-bold text-text">Runs</h2>
        <p className="text-muted mt-1">{total} runs total</p>
      </div>

      {isLoading ? (
        <p className="text-muted text-sm">Loading...</p>
      ) : runs.length === 0 ? (
        <Card className="text-center py-12">
          <p className="text-muted">No workflow runs yet.</p>
        </Card>
      ) : (
        <>
          <Card className="p-0 overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border bg-surface">
                  <th className="text-left px-5 py-3 font-medium text-muted">
                    Status
                  </th>
                  <th className="text-left px-5 py-3 font-medium text-muted">
                    Run
                  </th>
                  <th className="text-left px-5 py-3 font-medium text-muted">
                    Steps
                  </th>
                  <th className="text-right px-5 py-3 font-medium text-muted">
                    Tokens
                  </th>
                  <th className="text-right px-5 py-3 font-medium text-muted">
                    Duration
                  </th>
                  <th className="text-right px-5 py-3 font-medium text-muted">
                    Timestamp
                  </th>
                </tr>
              </thead>
              <tbody>
                {runs.map((run) => {
                  const duration = formatDuration(run);
                  const tokens = totalTokens(run);
                  const tokensDisplay =
                    tokens.input + tokens.output > 0
                      ? `${(tokens.input + tokens.output).toLocaleString()}`
                      : "--";

                  return (
                    <tr
                      key={run.id}
                      className="border-b border-border last:border-0 hover:bg-surface/50 cursor-pointer transition-colors"
                      onClick={() =>
                        navigate({
                          to: "/tasks/$taskId",
                          params: { taskId: run.workflow_id },
                        })
                      }
                    >
                      <td className="px-5 py-3">
                        <Badge status={run.status} />
                      </td>
                      <td className="px-5 py-3">
                        <span className="font-medium text-text">
                          Run #{run.run_number}
                        </span>
                        <span className="text-xs text-muted ml-2 font-mono">
                          {run.workflow_id.slice(0, 8)}
                        </span>
                      </td>
                      <td className="px-5 py-3 text-muted">
                        {stepsProgress(run)}
                      </td>
                      <td className="px-5 py-3 text-right text-muted font-mono text-xs">
                        {tokensDisplay}
                      </td>
                      <td className="px-5 py-3 text-right text-muted">
                        {duration ?? "--"}
                      </td>
                      <td className="px-5 py-3 text-right text-muted text-xs">
                        {new Date(run.created_at).toLocaleString()}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </Card>

          {totalPages > 1 && (
            <div className="flex items-center justify-center gap-2">
              <Button
                variant="ghost"
                size="sm"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                Previous
              </Button>
              <span className="text-sm text-muted">
                Page {page} of {totalPages}
              </span>
              <Button
                variant="ghost"
                size="sm"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
