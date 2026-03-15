import { useState } from "react";
import { Plus } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { listAgents } from "../../api/agents";
import { SubAgentChips } from "./SubAgentChips";
import { SubAgentPickerModal } from "./SubAgentPickerModal";
import type { SubAgentConfig } from "../../types";

const EXECUTION_MODE_OPTIONS = [
  { value: "autonomous", label: "Autonomous (Claude 판단)" },
  { value: "sequential", label: "Sequential (순서대로)" },
  { value: "parallel", label: "Parallel (동시 실행)" },
] as const;

type ExecutionMode = "autonomous" | "sequential" | "parallel";

interface SubAgentSectionProps {
  currentAgentId: string;
  subAgents: SubAgentConfig[];
  executionMode: ExecutionMode;
  parentAgentIds: string[];
  onSubAgentsChange: (subAgents: SubAgentConfig[]) => void;
  onExecutionModeChange: (mode: ExecutionMode) => void;
}

export function SubAgentSection({
  currentAgentId,
  subAgents,
  executionMode,
  parentAgentIds,
  onSubAgentsChange,
  onExecutionModeChange,
}: SubAgentSectionProps) {
  const [isModalOpen, setIsModalOpen] = useState(false);

  const { data: agentsData } = useQuery({
    queryKey: ["agents"],
    queryFn: listAgents,
    staleTime: 5 * 60 * 1000,
  });

  const selectedIds = subAgents.map((sa) => sa.sub_agent_id);

  function handleModalConfirm(confirmedIds: string[]) {
    const existingMap = new Map(subAgents.map((sa) => [sa.sub_agent_id, sa]));

    const updated: SubAgentConfig[] = confirmedIds.map((id, index) => {
      const existing = existingMap.get(id);
      if (existing) {
        return existing;
      }
      const agent = agentsData?.items.find((a) => a.id === id);
      return {
        sub_agent_id: id,
        sub_agent_name: agent?.name ?? id,
        sub_agent_description: agent?.system_prompt ?? null,
        max_calls: 10,
        timeout_seconds: 300,
        condition: null,
        priority: index,
      };
    });

    onSubAgentsChange(updated);
    setIsModalOpen(false);
  }

  function handleRemove(id: string) {
    onSubAgentsChange(subAgents.filter((sa) => sa.sub_agent_id !== id));
  }

  function handleUpdate(id: string, updates: Partial<SubAgentConfig>) {
    onSubAgentsChange(
      subAgents.map((sa) =>
        sa.sub_agent_id === id ? { ...sa, ...updates } : sa
      )
    );
  }

  return (
    <div className="flex flex-col gap-2">
      {/* Header */}
      <div className="flex items-center justify-between">
        <label className="text-sm font-medium text-text">SubAgents</label>
        <button
          type="button"
          onClick={() => setIsModalOpen(true)}
          className="inline-flex items-center gap-1 px-2 py-1 text-xs text-muted hover:text-primary border border-border hover:border-primary rounded-md cursor-pointer transition-colors"
        >
          <Plus size={12} />
          <span>추가</span>
        </button>
      </div>

      {/* Execution Mode */}
      <select
        className="border border-border rounded-lg px-3 py-2 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary cursor-pointer"
        value={executionMode}
        onChange={(e) => onExecutionModeChange(e.target.value as ExecutionMode)}
      >
        {EXECUTION_MODE_OPTIONS.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>

      {/* SubAgent Chips */}
      <SubAgentChips
        subAgents={subAgents}
        onRemove={handleRemove}
        onUpdate={handleUpdate}
      />

      {/* Picker Modal */}
      {isModalOpen && (
        <SubAgentPickerModal
          currentAgentId={currentAgentId}
          selectedIds={selectedIds}
          parentAgentIds={parentAgentIds}
          onConfirm={handleModalConfirm}
          onCancel={() => setIsModalOpen(false)}
        />
      )}
    </div>
  );
}
