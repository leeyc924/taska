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
import { ToastContainer } from "../ui/Toast";
import { useToast } from "../../hooks/useToast";
import { runWorkflow, pauseRun, resumeRun } from "../../api/workflows";
import { isValidTransition, getTransitionAction } from "../../utils/kanban-rules";
import type { Task, TaskStatus } from "../../types";

const COLUMN_ORDER: TaskStatus[] = ["pending", "running", "paused", "done", "failed"];

interface KanbanBoardProps {
  readonly tasks: Task[];
  readonly projectId: string;
}

export function KanbanBoard({ tasks, projectId }: KanbanBoardProps) {
  const [activeTask, setActiveTask] = useState<Task | null>(null);
  const queryClient = useQueryClient();
  const { toasts, addToast, removeToast } = useToast();

  const invalidateTasks = () => {
    queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
  };

  const workflowRunMutation = useMutation({
    mutationFn: (workflowId: string) => runWorkflow(workflowId),
    onSuccess: invalidateTasks,
    onError: (err: Error) => addToast("error", err.message),
  });

  const pauseMutation = useMutation({
    mutationFn: (runId: string) => pauseRun(runId),
    onSuccess: invalidateTasks,
    onError: (err: Error) => addToast("error", err.message),
  });

  const resumeMutation = useMutation({
    mutationFn: (runId: string) => resumeRun(runId),
    onSuccess: invalidateTasks,
    onError: (err: Error) => addToast("error", err.message),
  });

  const isMutating =
    workflowRunMutation.isPending ||
    pauseMutation.isPending ||
    resumeMutation.isPending;

  const grouped = COLUMN_ORDER.reduce<Record<TaskStatus, Task[]>>(
    (acc, status) => {
      acc[status] = tasks.filter((t) => t.status === status);
      return acc;
    },
    { pending: [], running: [], paused: [], done: [], failed: [] },
  );

  function handleDragStart(event: DragStartEvent) {
    if (isMutating) return;
    const task = tasks.find((t) => t.id === event.active.id);
    setActiveTask(task ?? null);
  }

  function handleDragEnd(event: DragEndEvent) {
    setActiveTask(null);
    const { active, over } = event;
    if (!over || isMutating) return;

    const taskId = active.id as string;
    const task = tasks.find((t) => t.id === taskId);
    if (!task) return;

    // Determine target column
    let targetStatus: TaskStatus | null = null;
    const overId = over.id as string;
    if (overId.startsWith("column-")) {
      targetStatus = overId.replace("column-", "") as TaskStatus;
    } else {
      const overTask = tasks.find((t) => t.id === overId);
      if (overTask) targetStatus = overTask.status;
    }

    if (!targetStatus || targetStatus === task.status) return;

    // Validate transition (structural check only)
    if (!isValidTransition(task.status, targetStatus)) return;

    const action = getTransitionAction(task.status, targetStatus);
    if (!action) return;

    switch (action) {
      case "run": {
        // Additional check: workflow must exist
        const workflowId = task.workflow_summary?.workflow_id;
        if (!workflowId) {
          addToast("warning", "Workflow를 먼저 구성하세요");
          return;
        }
        workflowRunMutation.mutate(workflowId);
        break;
      }
      case "pause": {
        const runId = task.workflow_summary?.latest_run_id;
        if (!runId) {
          addToast("error", "실행 중인 Workflow가 없습니다");
          return;
        }
        pauseMutation.mutate(runId);
        break;
      }
      case "resume": {
        const runId = task.workflow_summary?.latest_run_id;
        if (!runId) {
          addToast("error", "일시정지된 Workflow가 없습니다");
          return;
        }
        resumeMutation.mutate(runId);
        break;
      }
    }
  }

  return (
    <>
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

      <ToastContainer toasts={toasts} onRemove={removeToast} />
    </>
  );
}
