import { ChevronDown, ChevronRight } from "lucide-react";
import type { Skill } from "../../api/skills";

interface SkillCategoryGroupProps {
  name: string;
  skills: Skill[];
  selectedSkills: ReadonlySet<string>;
  isExpanded: boolean;
  onToggleExpand: () => void;
  onToggleSkill: (skillId: string) => void;
}

export function SkillCategoryGroup({
  name,
  skills,
  selectedSkills,
  isExpanded,
  onToggleExpand,
  onToggleSkill,
}: SkillCategoryGroupProps) {
  const selectedCount = skills.filter((s) => selectedSkills.has(s.id)).length;

  return (
    <div className="border border-border rounded-lg overflow-hidden">
      <button
        type="button"
        onClick={onToggleExpand}
        className="flex items-center justify-between w-full px-3 py-2 bg-background hover:bg-[#F8F9FA] transition-colors cursor-pointer"
      >
        <div className="flex items-center gap-2">
          {isExpanded ? (
            <ChevronDown size={16} className="text-muted" />
          ) : (
            <ChevronRight size={16} className="text-muted" />
          )}
          <span className="text-sm font-medium text-text">{name}</span>
        </div>
        <span className="text-xs text-muted">
          ({selectedCount}/{skills.length})
        </span>
      </button>

      {isExpanded && (
        <div className="border-t border-border max-h-60 overflow-y-auto">
          {skills.map((skill) => {
            const isChecked = selectedSkills.has(skill.id);
            return (
              <label
                key={skill.id}
                className="flex items-start gap-3 px-3 py-1.5 hover:bg-[#F1F5F9] cursor-pointer transition-colors"
              >
                <input
                  type="checkbox"
                  checked={isChecked}
                  onChange={() => onToggleSkill(skill.id)}
                  className="mt-0.5 accent-primary cursor-pointer"
                />
                <div className="flex flex-col min-w-0">
                  <span className="text-sm text-text leading-snug">{skill.name}</span>
                  {skill.description && (
                    <span className="text-xs text-muted truncate leading-snug">
                      {skill.description}
                    </span>
                  )}
                </div>
              </label>
            );
          })}
        </div>
      )}
    </div>
  );
}
