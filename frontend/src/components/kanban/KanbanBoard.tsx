import { useState } from "react";
import {
  DndContext,
  closestCenter,
  DragOverlay,
} from "@dnd-kit/core";
import type { DragEndEvent, DragStartEvent } from "@dnd-kit/core";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { KanbanColumn } from "./KanbanColumn";
import { KanbanCard } from "./KanbanCard";
import { updateTask } from "../../api/tasks";
import type { Task, TaskStatus } from "../../types";

const COLUMN_ORDER: TaskStatus[] = ["pending", "running", "paused", "done", "failed"];
const DRAGGABLE_STATUSES: TaskStatus[] = ["pending", "paused"];

interface KanbanBoardProps {
  tasks: Task[];
  projectId: string;
}

export function KanbanBoard({ tasks, projectId }: KanbanBoardProps) {
  const [activeTask, setActiveTask] = useState<Task | null>(null);
  const queryClient = useQueryClient();

  const updateMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: TaskStatus }) =>
      updateTask(id, { status }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
    },
  });

  const grouped = COLUMN_ORDER.reduce<Record<TaskStatus, Task[]>>(
    (acc, status) => {
      acc[status] = tasks.filter((t) => t.status === status);
      return acc;
    },
    { pending: [], running: [], paused: [], done: [], failed: [] }
  );

  function handleDragStart(event: DragStartEvent) {
    const task = tasks.find((t) => t.id === event.active.id);
    setActiveTask(task ?? null);
  }

  function handleDragEnd(event: DragEndEvent) {
    setActiveTask(null);
    const { active, over } = event;
    if (!over) return;

    const taskId = active.id as string;
    const task = tasks.find((t) => t.id === taskId);
    if (!task) return;

    // Determine target column from droppable id (column-<status>) or card id
    let targetStatus: TaskStatus | null = null;

    const overId = over.id as string;
    if (overId.startsWith("column-")) {
      targetStatus = overId.replace("column-", "") as TaskStatus;
    } else {
      // Dropped on another card — find which column it belongs to
      const overTask = tasks.find((t) => t.id === overId);
      if (overTask) targetStatus = overTask.status;
    }

    if (!targetStatus || targetStatus === task.status) return;

    // Drag constraints: only Pending ↔ Paused
    if (
      !DRAGGABLE_STATUSES.includes(task.status) ||
      !DRAGGABLE_STATUSES.includes(targetStatus)
    ) {
      return;
    }

    updateMutation.mutate({ id: taskId, status: targetStatus });
  }

  return (
    <DndContext
      collisionDetection={closestCenter}
      onDragStart={handleDragStart}
      onDragEnd={handleDragEnd}
    >
      <div className="grid grid-cols-5 gap-4 overflow-x-auto">
        {COLUMN_ORDER.map((status) => (
          <KanbanColumn key={status} status={status} tasks={grouped[status]} />
        ))}
      </div>

      <DragOverlay>
        {activeTask && <KanbanCard task={activeTask} isDraggable={false} />}
      </DragOverlay>
    </DndContext>
  );
}
