import { Sparkles } from "lucide-react";
import type { SuggestedStep } from "../../api/workflows";

interface WorkflowPreviewProps {
  steps: SuggestedStep[];
  agents: Record<string, string>;
  onSave: () => void;
  saving: boolean;
}

export function WorkflowPreview({
  steps,
  agents,
  onSave,
  saving,
}: WorkflowPreviewProps) {
  if (steps.length === 0) {
    return (
      <p className="text-sm text-muted">
        No matching agents found for this task description.
      </p>
    );
  }

  const sorted = [...steps].sort((a, b) => a.order - b.order);

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-2">
        <Sparkles size={14} className="text-accent" />
        <span className="text-xs font-semibold text-accent">
          Suggested Workflow
        </span>
      </div>

      <div className="flex flex-col gap-2">
        {sorted.map((step) => {
          const agentName = agents[step.agent_id] ?? step.agent_id.slice(0, 8);
          return (
            <div
              key={`${step.agent_id}-${step.order}`}
              className="flex items-start gap-3 bg-base border border-border rounded px-3 py-2"
            >
              <span className="shrink-0 w-6 h-6 flex items-center justify-center rounded-full bg-accent/10 text-accent text-xs font-bold">
                {step.order}
              </span>
              <div className="flex flex-col gap-0.5">
                <span className="text-sm font-medium text-text">
                  {agentName}
                </span>
                <span className="text-xs text-muted">{step.rationale}</span>
              </div>
            </div>
          );
        })}
      </div>

      <button
        type="button"
        onClick={onSave}
        disabled={saving}
        className="self-start px-4 py-1.5 text-sm font-medium rounded bg-accent text-white hover:bg-accent/90 transition-colors disabled:opacity-50"
      >
        {saving ? "Saving..." : "Save Workflow"}
      </button>
    </div>
  );
}
