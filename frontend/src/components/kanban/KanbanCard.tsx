import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { Link } from "@tanstack/react-router";
import { GripVertical } from "lucide-react";
import { Badge } from "../ui/Badge";
import { ProgressBar } from "../ui/ProgressBar";
import type { Task } from "../../types";

interface KanbanCardProps {
  task: Task;
  isDraggable?: boolean;
}

export function KanbanCard({ task, isDraggable = false }: KanbanCardProps) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } =
    useSortable({ id: task.id, disabled: !isDraggable });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  return (
    <div ref={setNodeRef} style={style}>
      <Link
        to="/tasks/$taskId"
        params={{ taskId: task.id }}
        onClick={(e) => { if (isDragging) e.preventDefault(); }}
        className={`block bg-surface border border-border rounded-lg p-3 flex flex-col gap-2 no-underline ${
          isDragging ? "opacity-50 shadow-lg" : "hover:shadow-sm"
        } transition-shadow duration-200`}
      >
        <div className="flex items-start gap-2">
          {isDraggable && (
            <button
              {...attributes}
              {...listeners}
              onClick={(e) => e.preventDefault()}
              className="mt-0.5 text-muted hover:text-text cursor-grab active:cursor-grabbing shrink-0"
            >
              <GripVertical size={14} />
            </button>
          )}
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-text truncate">{task.title}</p>
            {task.description && (
              <p className="text-xs text-muted mt-0.5 line-clamp-2">{task.description}</p>
            )}
          </div>
        </div>

        <div className="flex items-center justify-between">
          <Badge status={task.status} />
          <span className="text-xs text-muted">
            {new Date(task.updated_at).toLocaleDateString()}
          </span>
        </div>

        {task.status === "running" && <ProgressBar value={50} className="mt-1" />}
      </Link>
    </div>
  );
}
