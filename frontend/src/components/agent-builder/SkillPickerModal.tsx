import { useState, useMemo, useCallback, useEffect } from "react";
import { Search, X } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { listSkills } from "../../api/skills";
import { Button } from "../ui/Button";
import { SkillCategoryGroup } from "./SkillCategoryGroup";

interface SkillPickerModalProps {
  selected: string[];
  onConfirm: (skills: string[]) => void;
  onCancel: () => void;
}

export function SkillPickerModal({
  selected,
  onConfirm,
  onCancel,
}: SkillPickerModalProps) {
  const [tempSelected, setTempSelected] = useState<ReadonlySet<string>>(
    () => new Set(selected)
  );
  const [searchQuery, setSearchQuery] = useState("");
  const [expandedCategories, setExpandedCategories] = useState<
    ReadonlySet<string>
  >(() => new Set<string>());

  const { data, isLoading, error } = useQuery({
    queryKey: ["skills"],
    queryFn: listSkills,
    staleTime: 5 * 60 * 1000,
  });

  // Auto-expand categories that have matching skills when searching.
  const filteredCategories = useMemo(() => {
    if (!data?.categories) return [];
    const query = searchQuery.toLowerCase().trim();
    if (!query) return data.categories;

    return data.categories
      .map((cat) => ({
        ...cat,
        skills: cat.skills.filter(
          (s) =>
            s.name.toLowerCase().includes(query) ||
            s.description.toLowerCase().includes(query)
        ),
      }))
      .filter((cat) => cat.skills.length > 0);
  }, [data, searchQuery]);

  // When searching, auto-expand all matching categories.
  useEffect(() => {
    if (searchQuery.trim()) {
      setExpandedCategories(
        new Set(filteredCategories.map((c) => c.name))
      );
    }
  }, [searchQuery, filteredCategories]);

  const handleToggleExpand = useCallback((categoryName: string) => {
    setExpandedCategories((prev) => {
      const next = new Set(prev);
      if (next.has(categoryName)) {
        next.delete(categoryName);
      } else {
        next.add(categoryName);
      }
      return next;
    });
  }, []);

  const handleToggleSkill = useCallback((skillId: string) => {
    setTempSelected((prev) => {
      const next = new Set(prev);
      if (next.has(skillId)) {
        next.delete(skillId);
      } else {
        next.add(skillId);
      }
      return next;
    });
  }, []);

  function handleConfirm() {
    onConfirm(Array.from(tempSelected));
  }

  // Close modal on Escape key.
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
          <h2 className="text-sm font-semibold text-text">스킬 선택</h2>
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
              placeholder="스킬 검색..."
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
        <div className="flex-1 overflow-y-auto px-4 py-3 flex flex-col gap-2">
          {isLoading && (
            <p className="text-sm text-muted text-center py-4">
              스킬 목록을 불러오는 중...
            </p>
          )}

          {error && (
            <p className="text-sm text-error text-center py-4">
              스킬 목록을 불러오지 못했습니다.
            </p>
          )}

          {!isLoading && !error && filteredCategories.length === 0 && (
            <p className="text-sm text-muted text-center py-4">
              {searchQuery
                ? "검색 결과가 없습니다."
                : "설치된 스킬이 없습니다."}
            </p>
          )}

          {filteredCategories.map((cat) => (
            <SkillCategoryGroup
              key={cat.name}
              name={cat.name}
              skills={cat.skills}
              selectedSkills={tempSelected}
              isExpanded={expandedCategories.has(cat.name)}
              onToggleExpand={() => handleToggleExpand(cat.name)}
              onToggleSkill={handleToggleSkill}
            />
          ))}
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
