import { Coins } from "lucide-react";
import { Badge } from "../ui/Badge";
import type { StepExecution } from "../../types";

interface SubAgentTreeProps {
  executions: StepExecution[];
}

function formatTokens(usage: StepExecution["token_usage"]): string {
  const total = (usage.input_tokens ?? 0) + (usage.output_tokens ?? 0);
  if (total === 0) return "–";
  return `${total.toLocaleString()} tok`;
}

export function SubAgentTree({ executions }: SubAgentTreeProps) {
  if (executions.length === 0) return null;

  return (
    <div className="mt-2 border border-dashed border-primary rounded-lg p-2 flex flex-col gap-1.5 min-w-[160px] max-w-[200px]">
      <p className="text-xs font-semibold text-primary mb-0.5">Sub-agents</p>
      {executions.map((exec) => (
        <div
          key={exec.id}
          className="flex items-center justify-between gap-2 bg-background rounded px-2 py-1"
        >
          <div className="flex items-center gap-1.5 min-w-0">
            <Badge status={exec.status} className="shrink-0" />
            <span className="text-xs text-muted truncate font-mono">
              {exec.id.slice(0, 8)}
            </span>
          </div>
          <div className="flex items-center gap-1 text-xs text-muted shrink-0">
            <Coins size={10} />
            <span>{formatTokens(exec.token_usage)}</span>
          </div>
        </div>
      ))}
    </div>
  );
}
