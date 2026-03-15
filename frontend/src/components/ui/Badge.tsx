import type { TaskStatus, RunStatus, ExecutionStatus } from "../../types";

type BadgeVariant = TaskStatus | RunStatus | ExecutionStatus | "cancelled" | "skipped";

const variantClasses: Record<BadgeVariant, string> = {
  done: "bg-green-100 text-green-700",
  running: "bg-blue-100 text-blue-700",
  pending: "bg-gray-100 text-gray-600",
  paused: "bg-yellow-100 text-yellow-700",
  failed: "bg-red-100 text-red-700",
  cancelled: "bg-gray-100 text-gray-500",
  skipped: "bg-gray-100 text-gray-400",
};

interface BadgeProps {
  status: BadgeVariant;
  className?: string;
}

export function Badge({ status, className = "" }: BadgeProps) {
  const classes = variantClasses[status] ?? "bg-gray-100 text-gray-600";
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${classes} ${className}`}
    >
      {status}
    </span>
  );
}
