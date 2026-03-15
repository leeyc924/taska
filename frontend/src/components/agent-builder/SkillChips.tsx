import { useState } from "react";
import { X, Plus } from "lucide-react";
import { SkillPickerModal } from "./SkillPickerModal";

interface SkillChipsProps {
  skills: string[];
  onChange: (skills: string[]) => void;
}

export function SkillChips({ skills, onChange }: SkillChipsProps) {
  const [isModalOpen, setIsModalOpen] = useState(false);

  function handleRemove(skillId: string) {
    onChange(skills.filter((s) => s !== skillId));
  }

  function handleModalConfirm(selected: string[]) {
    onChange(selected);
    setIsModalOpen(false);
  }

  return (
    <div className="flex flex-col gap-2">
      <label className="text-sm font-medium text-text">Skills</label>
      <div className="flex flex-wrap gap-1.5 min-h-[36px] border border-border rounded-lg p-2 bg-background">
        {skills.map((skill) => (
          <span
            key={skill}
            className="inline-flex items-center gap-1 px-2 py-0.5 bg-[#EEF2FF] text-primary text-xs rounded-full"
          >
            {skill}
            <button
              type="button"
              onClick={() => handleRemove(skill)}
              className="hover:text-error cursor-pointer transition-colors"
            >
              <X size={10} />
            </button>
          </span>
        ))}
        <button
          type="button"
          onClick={() => setIsModalOpen(true)}
          className="inline-flex items-center gap-1 px-2 py-0.5 text-xs text-muted hover:text-primary cursor-pointer transition-colors"
        >
          <Plus size={14} />
          <span>스킬 선택</span>
        </button>
      </div>
      {isModalOpen && (
        <SkillPickerModal
          selected={skills}
          onConfirm={handleModalConfirm}
          onCancel={() => setIsModalOpen(false)}
        />
      )}
    </div>
  );
}
