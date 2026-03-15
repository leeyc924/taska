import { Sparkles, Play } from "lucide-react";
import { WorkflowStepItem } from "./WorkflowStepItem";
import { AgentDropdown } from "./AgentDropdown";
import type { Workflow, Agent } from "../../types";

interface StepData {
  readonly agent_id: string;
  readonly order: number;
}

interface WorkflowEditorProps {
  readonly workflow: Workflow | null;
  readonly agents: readonly Agent[];
  readonly taskDescription: string | null;
  readonly isRunning: boolean;
  readonly isGenerating: boolean;
  readonly onGenerate: () => void;
  readonly onUpdateSteps: (steps: StepData[]) => void;
  readonly onAddAgent: (agentId: string) => void;
  readonly onRun: () => void;
}

export function WorkflowEditor({
  workflow, agents, taskDescription, isRunning, isGenerating,
  onGenerate, onUpdateSteps, onAddAgent, onRun,
}: WorkflowEditorProps) {
  const agentsMap = new Map(agents.map((a) => [a.id, a]));
  const steps = workflow?.steps ? [...workflow.steps].sort((a, b) => a.order - b.order) : [];

  function handleMoveUp(index: number) {
    if (index <= 0) return;
    const newSteps = [...steps];
    [newSteps[index - 1], newSteps[index]] = [newSteps[index], newSteps[index - 1]];
    onUpdateSteps(newSteps.map((s, i) => ({ agent_id: s.agent_id, order: i + 1 })));
  }

  function handleMoveDown(index: number) {
    if (index >= steps.length - 1) return;
    const newSteps = [...steps];
    [newSteps[index], newSteps[index + 1]] = [newSteps[index + 1], newSteps[index]];
    onUpdateSteps(newSteps.map((s, i) => ({ agent_id: s.agent_id, order: i + 1 })));
  }

  function handleRemove(index: number) {
    const newSteps = steps.filter((_, i) => i !== index);
    onUpdateSteps(newSteps.map((s, i) => ({ agent_id: s.agent_id, order: i + 1 })));
  }

  if (!workflow) {
    return (
      <div className="flex flex-col gap-4">
        <h3 className="text-sm font-semibold text-text">Workflow</h3>
        <div className="flex flex-col gap-3 bg-surface border border-border rounded-lg p-4">
          <p className="text-sm text-muted">워크플로우가 없습니다</p>
          {taskDescription ? (
            <button type="button" onClick={onGenerate} disabled={isGenerating}
              className="self-start flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded bg-accent text-white hover:bg-accent/90 transition-colors disabled:opacity-50">
              <Sparkles size={14} />
              {isGenerating ? "생성 중..." : "✨ AI 추천 생성"}
            </button>
          ) : (
            <p className="text-xs text-muted">AI 추천을 받으려면 Task 설명을 입력해주세요.</p>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-text">Workflow</h3>
        {taskDescription && (
          <button type="button" onClick={onGenerate} disabled={isGenerating || isRunning}
            className="flex items-center gap-1.5 px-2 py-1 text-xs font-medium rounded bg-accent text-white hover:bg-accent/90 transition-colors disabled:opacity-50">
            <Sparkles size={12} />
            {isGenerating ? "생성 중..." : "AI 추천 생성"}
          </button>
        )}
      </div>

      <div className="flex flex-col gap-2">
        {steps.map((step, index) => {
          const agent = agentsMap.get(step.agent_id);
          return (
            <WorkflowStepItem key={step.id}
              order={index + 1}
              agentName={agent?.name ?? step.agent_id.slice(0, 8)}
              agentModel={agent?.model ?? ""}
              isFirst={index === 0} isLast={index === steps.length - 1}
              disabled={isRunning}
              onMoveUp={() => handleMoveUp(index)}
              onMoveDown={() => handleMoveDown(index)}
              onRemove={() => handleRemove(index)}
            />
          );
        })}
      </div>

      <AgentDropdown agents={[...agents]} onAdd={onAddAgent} disabled={isRunning} />

      <button type="button" onClick={onRun}
        disabled={isRunning || steps.length === 0}
        aria-label="워크플로우 실행"
        className="flex items-center justify-center gap-2 w-full px-4 py-2.5 text-sm font-semibold rounded-lg bg-primary text-white hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-colors">
        <Play size={16} />
        {isRunning ? "실행 중..." : "워크플로우 실행"}
      </button>
    </div>
  );
}
