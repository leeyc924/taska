import { useState, useMemo, useCallback, useEffect } from "react";
import { Search, X } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { listAgents } from "../../api/agents";
import { Button } from "../ui/Button";

interface SubAgentPickerModalProps {
  currentAgentId: string;
  selectedIds: string[];
  parentAgentIds: string[];
  onConfirm: (ids: string[]) => void;
  onCancel: () => void;
}

export function SubAgentPickerModal({
  currentAgentId,
  selectedIds,
  parentAgentIds,
  onConfirm,
  onCancel,
}: SubAgentPickerModalProps) {
  const [tempSelected, setTempSelected] = useState<ReadonlySet<string>>(
    () => new Set(selectedIds)
  );
  const [searchQuery, setSearchQuery] = useState("");

  const { data, isLoading, error } = useQuery({
    queryKey: ["agents"],
    queryFn: listAgents,
    staleTime: 5 * 60 * 1000,
  });

  const excludedIds = useMemo(
    () => new Set([currentAgentId, ...parentAgentIds]),
    [currentAgentId, parentAgentIds]
  );

  const filteredAgents = useMemo(() => {
    if (!data?.items) return [];
    const query = searchQuery.toLowerCase().trim();
    return data.items.filter((agent) => {
      if (excludedIds.has(agent.id)) return false;
      if (query && !agent.name.toLowerCase().includes(query)) return false;
      return true;
    });
  }, [data, excludedIds, searchQuery]);

  const handleToggleAgent = useCallback((agentId: string) => {
    setTempSelected((prev) => {
      const next = new Set(prev);
      if (next.has(agentId)) {
        next.delete(agentId);
      } else {
        next.add(agentId);
      }
      return next;
    });
  }, []);

  function handleConfirm() {
    onConfirm(Array.from(tempSelected));
  }

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        onCancel();
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onCancel]);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40"
      onClick={(e) => {
        if (e.target === e.currentTarget) onCancel();
      }}
    >
      <div className="bg-white rounded-xl shadow-xl w-full max-w-lg max-h-[80vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-4 py-3 border-b border-border">
          <h2 className="text-sm font-semibold text-text">SubAgent 선택</h2>
          <button
            type="button"
            onClick={onCancel}
            className="text-muted hover:text-text cursor-pointer transition-colors"
          >
            <X size={18} />
          </button>
        </div>

        {/* Search */}
        <div className="px-4 py-3 border-b border-border">
          <div className="flex items-center gap-2 border border-border rounded-lg px-3 py-2 bg-background focus-within:ring-2 focus-within:ring-primary">
            <Search size={14} className="text-muted" />
            <input
              type="text"
              placeholder="에이전트 검색..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="flex-1 text-sm text-text bg-transparent outline-none placeholder-muted"
              autoFocus
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => setSearchQuery("")}
                className="text-muted hover:text-text cursor-pointer transition-colors"
              >
                <X size={14} />
              </button>
            )}
          </div>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto px-4 py-3 flex flex-col gap-1">
          {isLoading && (
            <p className="text-sm text-muted text-center py-4">
              에이전트 목록을 불러오는 중...
            </p>
          )}

          {error && (
            <p className="text-sm text-error text-center py-4">
              에이전트 목록을 불러오지 못했습니다.
            </p>
          )}

          {!isLoading && !error && filteredAgents.length === 0 && (
            <p className="text-sm text-muted text-center py-4">
              {searchQuery
                ? "검색 결과가 없습니다."
                : "선택 가능한 에이전트가 없습니다."}
            </p>
          )}

          {filteredAgents.map((agent) => {
            const isChecked = tempSelected.has(agent.id);
            return (
              <label
                key={agent.id}
                className="flex items-start gap-3 px-3 py-2 rounded-lg hover:bg-[#F8F9FA] cursor-pointer transition-colors"
              >
                <input
                  type="checkbox"
                  checked={isChecked}
                  onChange={() => handleToggleAgent(agent.id)}
                  className="mt-0.5 accent-primary cursor-pointer"
                />
                <div className="flex flex-col gap-0.5 min-w-0">
                  <span className="text-sm text-text">{agent.name}</span>
                  {agent.system_prompt && (
                    <span className="text-xs text-muted truncate">
                      {agent.system_prompt.slice(0, 80)}
                    </span>
                  )}
                </div>
              </label>
            );
          })}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-4 py-3 border-t border-border">
          <span className="text-xs text-muted">
            {tempSelected.size}개 선택됨
          </span>
          <div className="flex gap-2">
            <Button type="button" variant="ghost" size="sm" onClick={onCancel}>
              취소
            </Button>
            <Button type="button" size="sm" onClick={handleConfirm}>
              확인
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
