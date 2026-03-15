import { useState, type KeyboardEvent } from "react";
import { X, Plus } from "lucide-react";

interface TagListProps {
  label: string;
  tags: string[];
  onChange: (tags: string[]) => void;
  placeholder?: string;
}

export function TagList({ label, tags, onChange, placeholder = "Add tag…" }: TagListProps) {
  const [input, setInput] = useState("");

  function addTag() {
    const value = input.trim();
    if (!value || tags.includes(value)) {
      setInput("");
      return;
    }
    onChange([...tags, value]);
    setInput("");
  }

  function removeTag(tag: string) {
    onChange(tags.filter((t) => t !== tag));
  }

  function handleKeyDown(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Enter") {
      e.preventDefault();
      addTag();
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <label className="text-sm font-medium text-text">{label}</label>
      <div className="flex flex-wrap gap-1.5 min-h-[36px] border border-border rounded-lg p-2 bg-background">
        {tags.map((tag) => (
          <span
            key={tag}
            className="inline-flex items-center gap-1 px-2 py-0.5 bg-[#EEF2FF] text-primary text-xs rounded-full"
          >
            {tag}
            <button
              type="button"
              onClick={() => removeTag(tag)}
              className="hover:text-error cursor-pointer transition-colors"
            >
              <X size={10} />
            </button>
          </span>
        ))}
        <div className="flex items-center gap-1 flex-1 min-w-[120px]">
          <input
            className="flex-1 text-xs text-text bg-transparent outline-none placeholder-muted"
            placeholder={placeholder}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
          />
          {input && (
            <button
              type="button"
              onClick={addTag}
              className="text-primary cursor-pointer hover:text-primary-hover"
            >
              <Plus size={14} />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
