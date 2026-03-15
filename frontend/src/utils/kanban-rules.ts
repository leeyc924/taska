import type { TaskStatus } from "../types";

/**
 * Valid kanban drag transitions:
 * - pending → running: start workflow
 * - running → paused: pause workflow
 * - paused → running: resume workflow
 *
 * Note: pending → running is structurally valid but requires a workflow to exist.
 * The workflow-existence check is done separately in KanbanBoard.
 */
const VALID_TRANSITIONS: ReadonlySet<string> = new Set([
  "pending->running",
  "running->paused",
  "paused->running",
]);

export function isValidTransition(from: TaskStatus, to: TaskStatus): boolean {
  if (from === to) return false;
  return VALID_TRANSITIONS.has(`${from}->${to}`);
}

export type TransitionAction = "run" | "pause" | "resume";

export function getTransitionAction(
  from: TaskStatus,
  to: TaskStatus,
): TransitionAction | null {
  const key = `${from}->${to}`;
  switch (key) {
    case "pending->running":
      return "run";
    case "running->paused":
      return "pause";
    case "paused->running":
      return "resume";
    default:
      return null;
  }
}

/** Statuses from which dragging is allowed */
export const DRAGGABLE_STATUSES: readonly TaskStatus[] = [
  "pending",
  "running",
  "paused",
];

/** Statuses to which dropping is allowed */
export const DROPPABLE_STATUSES: readonly TaskStatus[] = [
  "running",
  "paused",
];
