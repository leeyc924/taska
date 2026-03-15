import { ChevronUp, ChevronDown, X } from "lucide-react";

interface WorkflowStepItemProps {
  readonly order: number;
  readonly agentName: string;
  readonly agentModel: string;
  readonly isFirst: boolean;
  readonly isLast: boolean;
  readonly disabled: boolean;
  readonly onMoveUp: () => void;
  readonly onMoveDown: () => void;
  readonly onRemove: () => void;
}

export function WorkflowStepItem({
  order, agentName, agentModel, isFirst, isLast, disabled,
  onMoveUp, onMoveDown, onRemove,
}: WorkflowStepItemProps) {
  return (
    <div className="flex items-center gap-3 px-3 py-2 bg-base border border-border rounded-lg">
      <span className="shrink-0 w-6 h-6 flex items-center justify-center rounded-full bg-accent/10 text-accent text-xs font-bold">
        {order}
      </span>
      <div className="flex-1 min-w-0">
        <span className="text-sm font-medium text-text">{agentName}</span>
        <span className="text-xs text-muted ml-2">{agentModel}</span>
      </div>
      <button type="button" onClick={onMoveUp} disabled={isFirst || disabled}
        aria-label="위로 이동"
        className="p-0.5 text-muted hover:text-text disabled:opacity-30 disabled:cursor-not-allowed transition-colors">
        <ChevronUp size={14} />
      </button>
      <button type="button" onClick={onMoveDown} disabled={isLast || disabled}
        aria-label="아래로 이동"
        className="p-0.5 text-muted hover:text-text disabled:opacity-30 disabled:cursor-not-allowed transition-colors">
        <ChevronDown size={14} />
      </button>
      <button type="button" onClick={onRemove} disabled={disabled}
        aria-label="삭제"
        className="p-0.5 text-muted hover:text-error disabled:opacity-30 disabled:cursor-not-allowed transition-colors">
        <X size={14} />
      </button>
    </div>
  );
}
