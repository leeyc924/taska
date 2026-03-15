import { useState, useEffect } from "react";
import { Pencil } from "lucide-react";
import { Badge } from "../ui/Badge";
import type { Task } from "../../types";

interface TaskInfoSectionProps {
  readonly task: Task;
  readonly onUpdate: (data: { title: string; description: string | null }) => void;
}

export function TaskInfoSection({ task, onUpdate }: TaskInfoSectionProps) {
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(task.title);
  const [description, setDescription] = useState(task.description ?? "");

  useEffect(() => {
    if (!editing) {
      setTitle(task.title);
      setDescription(task.description ?? "");
    }
  }, [task.title, task.description, editing]);

  function handleSave() {
    onUpdate({ title, description: description || null });
    setEditing(false);
  }

  function handleCancel() {
    setTitle(task.title);
    setDescription(task.description ?? "");
    setEditing(false);
  }

  if (editing) {
    return (
      <div className="flex flex-col gap-3">
        <Badge status={task.status} />
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          className="text-xl font-bold bg-base border border-border rounded px-3 py-1.5 text-text focus:outline-none focus:ring-1 focus:ring-primary"
        />
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="설명을 입력하세요..."
          rows={3}
          className="text-sm bg-base border border-border rounded px-3 py-2 text-text resize-none focus:outline-none focus:ring-1 focus:ring-primary"
        />
        <div className="flex gap-2">
          <button
            type="button"
            onClick={handleSave}
            className="px-3 py-1 text-sm font-medium rounded bg-primary text-white hover:bg-primary/90 transition-colors"
          >
            저장
          </button>
          <button
            type="button"
            onClick={handleCancel}
            className="px-3 py-1 text-sm font-medium rounded bg-border text-text hover:bg-border/80 transition-colors"
          >
            취소
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-3">
        <h2 className="text-2xl font-bold text-text">{task.title}</h2>
        <Badge status={task.status} />
        <button
          type="button"
          onClick={() => setEditing(true)}
          className="p-1 text-muted hover:text-text transition-colors"
          aria-label="편집"
        >
          <Pencil size={14} />
        </button>
      </div>
      {task.description && (
        <p className="text-sm text-muted">{task.description}</p>
      )}
    </div>
  );
}
