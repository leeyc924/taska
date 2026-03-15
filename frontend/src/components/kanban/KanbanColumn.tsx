import { useDroppable } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import { KanbanCard } from "./KanbanCard";
import type { Task, TaskStatus } from "../../types";

const DRAGGABLE_STATUSES: TaskStatus[] = ["pending", "paused"];

const columnConfig: Record<TaskStatus, { label: string; headerColor: string }> = {
  pending: { label: "Pending", headerColor: "text-gray-600" },
  running: { label: "Running", headerColor: "text-blue-600" },
  paused: { label: "Paused", headerColor: "text-yellow-600" },
  done: { label: "Done", headerColor: "text-green-600" },
  failed: { label: "Failed", headerColor: "text-red-600" },
};

interface KanbanColumnProps {
  status: TaskStatus;
  tasks: Task[];
}

export function KanbanColumn({ status, tasks }: KanbanColumnProps) {
  const isDroppable = DRAGGABLE_STATUSES.includes(status);
  const isDraggableColumn = isDroppable;
  const { label, headerColor } = columnConfig[status];

  const { setNodeRef, isOver } = useDroppable({
    id: `column-${status}`,
    disabled: !isDroppable,
  });

  return (
    <div className="flex flex-col gap-3 min-w-0">
      {/* Column Header */}
      <div className="flex items-center justify-between px-1">
        <h3 className={`text-sm font-semibold ${headerColor}`}>{label}</h3>
        <span className="text-xs bg-border text-muted rounded-full px-2 py-0.5">
          {tasks.length}
        </span>
      </div>

      {/* Droppable Area */}
      <div
        ref={setNodeRef}
        className={`flex flex-col gap-2 min-h-[120px] rounded-xl p-2 transition-colors duration-200 ${
          isOver ? "bg-[#EEF2FF]" : "bg-background"
        }`}
      >
        <SortableContext
          items={tasks.map((t) => t.id)}
          strategy={verticalListSortingStrategy}
        >
          {tasks.map((task) => (
            <KanbanCard
              key={task.id}
              task={task}
              isDraggable={isDraggableColumn}
            />
          ))}
        </SortableContext>

        {tasks.length === 0 && (
          <div className="flex-1 flex items-center justify-center text-xs text-muted py-4">
            {isDroppable ? "Drop here" : "Empty"}
          </div>
        )}
      </div>
    </div>
  );
}
