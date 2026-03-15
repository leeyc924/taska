import { useState } from "react";
import { X, ChevronDown, ChevronUp } from "lucide-react";
import type { SubAgentConfig } from "../../types";

interface SubAgentChipsProps {
  subAgents: SubAgentConfig[];
  onRemove: (id: string) => void;
  onUpdate: (id: string, updates: Partial<SubAgentConfig>) => void;
}

interface SubAgentCardProps {
  subAgent: SubAgentConfig;
  onRemove: (id: string) => void;
  onUpdate: (id: string, updates: Partial<SubAgentConfig>) => void;
}

function SubAgentCard({ subAgent, onRemove, onUpdate }: SubAgentCardProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  return (
    <div className="border border-border rounded-lg overflow-hidden">
      {/* Header */}
      <div className="flex items-center gap-2 px-3 py-2 bg-background">
        <button
          type="button"
          onClick={() => setIsExpanded((prev) => !prev)}
          className="text-muted hover:text-text cursor-pointer transition-colors"
        >
          {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
        </button>
        <span className="flex-1 text-sm font-medium text-text truncate">
          {subAgent.sub_agent_name}
        </span>
        {subAgent.condition && (
          <span className="text-xs text-muted truncate max-w-[120px]">
            {subAgent.condition}
          </span>
        )}
        <button
          type="button"
          onClick={() => onRemove(subAgent.sub_agent_id)}
          className="text-muted hover:text-error cursor-pointer transition-colors"
        >
          <X size={14} />
        </button>
      </div>

      {/* Expanded Details */}
      {isExpanded && (
        <div className="border-t border-border px-3 py-3 flex flex-col gap-3 bg-background">
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-muted">Max Calls</label>
            <input
              type="number"
              className="border border-border rounded-md px-2 py-1.5 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary"
              value={subAgent.max_calls}
              onChange={(e) =>
                onUpdate(subAgent.sub_agent_id, {
                  max_calls: Number(e.target.value),
                })
              }
              min={1}
              max={100}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-muted">
              Timeout (seconds)
            </label>
            <input
              type="number"
              className="border border-border rounded-md px-2 py-1.5 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary"
              value={subAgent.timeout_seconds}
              onChange={(e) =>
                onUpdate(subAgent.sub_agent_id, {
                  timeout_seconds: Number(e.target.value),
                })
              }
              min={1}
              max={3600}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-muted">Condition</label>
            <input
              type="text"
              className="border border-border rounded-md px-2 py-1.5 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary"
              placeholder="Optional condition..."
              value={subAgent.condition ?? ""}
              onChange={(e) =>
                onUpdate(subAgent.sub_agent_id, {
                  condition: e.target.value || null,
                })
              }
            />
          </div>
        </div>
      )}
    </div>
  );
}

export function SubAgentChips({ subAgents, onRemove, onUpdate }: SubAgentChipsProps) {
  if (subAgents.length === 0) {
    return (
      <p className="text-xs text-muted text-center py-3">
        추가된 SubAgent가 없습니다.
      </p>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      {subAgents.map((subAgent) => (
        <SubAgentCard
          key={subAgent.sub_agent_id}
          subAgent={subAgent}
          onRemove={onRemove}
          onUpdate={onUpdate}
        />
      ))}
    </div>
  );
}
