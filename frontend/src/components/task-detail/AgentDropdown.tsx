import { useState } from "react";
import { Plus } from "lucide-react";
import type { Agent } from "../../types";

interface AgentDropdownProps {
  readonly agents: readonly Agent[];
  readonly onAdd: (agentId: string) => void;
  readonly disabled: boolean;
}

export function AgentDropdown({ agents, onAdd, disabled }: AgentDropdownProps) {
  const [selectedId, setSelectedId] = useState("");

  function handleAdd() {
    if (!selectedId) return;
    onAdd(selectedId);
    setSelectedId("");
  }

  return (
    <div className="flex gap-2">
      <select
        value={selectedId}
        onChange={(e) => setSelectedId(e.target.value)}
        disabled={disabled}
        className="flex-1 text-sm bg-base border border-border rounded px-2 py-1.5 text-text focus:outline-none focus:ring-1 focus:ring-primary disabled:opacity-50"
      >
        <option value="">Agent 선택...</option>
        {agents.map((agent) => (
          <option key={agent.id} value={agent.id}>{agent.name}</option>
        ))}
      </select>
      <button type="button" onClick={handleAdd} disabled={disabled}
        aria-label="추가"
        className="flex items-center gap-1 px-3 py-1.5 text-sm font-medium rounded bg-border text-text hover:bg-border/80 disabled:opacity-50 disabled:cursor-not-allowed transition-colors">
        <Plus size={14} />
        추가
      </button>
    </div>
  );
}
