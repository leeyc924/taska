interface ContextDiffPanelProps {
  inputContext: Record<string, unknown> | null;
  outputContext: Record<string, unknown> | null;
}

type DiffStatus = "added" | "changed" | "removed" | "unchanged";

interface DiffEntry {
  key: string;
  status: DiffStatus;
  inputValue: unknown;
  outputValue: unknown;
}

function computeDiff(
  input: Record<string, unknown>,
  output: Record<string, unknown>
): readonly DiffEntry[] {
  const allKeys = new Set([...Object.keys(input), ...Object.keys(output)]);
  const entries: DiffEntry[] = [];

  for (const key of allKeys) {
    const inInput = key in input;
    const inOutput = key in output;

    if (!inInput && inOutput) {
      entries.push({ key, status: "added", inputValue: undefined, outputValue: output[key] });
    } else if (inInput && !inOutput) {
      entries.push({ key, status: "removed", inputValue: input[key], outputValue: undefined });
    } else if (JSON.stringify(input[key]) !== JSON.stringify(output[key])) {
      entries.push({ key, status: "changed", inputValue: input[key], outputValue: output[key] });
    } else {
      entries.push({ key, status: "unchanged", inputValue: input[key], outputValue: output[key] });
    }
  }

  return entries;
}

const statusColors: Record<DiffStatus, string> = {
  added: "bg-green-50 text-green-800",
  changed: "bg-green-50 text-green-800",
  removed: "bg-red-50 text-red-800",
  unchanged: "text-muted",
};

function formatValue(value: unknown): string {
  if (value === undefined) return "-";
  if (typeof value === "string") return value;
  return JSON.stringify(value);
}

export function ContextDiffPanel({ inputContext, outputContext }: ContextDiffPanelProps) {
  const input = inputContext ?? {};
  const output = outputContext ?? {};
  const diff = computeDiff(input, output);

  if (diff.length === 0) {
    return <p className="text-xs text-muted">No context data.</p>;
  }

  return (
    <div className="text-xs border border-border rounded overflow-hidden">
      <div className="grid grid-cols-3 gap-0">
        {/* Header */}
        <div className="px-2 py-1 font-semibold bg-surface border-b border-border">Key</div>
        <div className="px-2 py-1 font-semibold bg-surface border-b border-border">Input</div>
        <div className="px-2 py-1 font-semibold bg-surface border-b border-border">Output</div>

        {diff.map(({ key, status, inputValue, outputValue }) => (
          <div key={key} className="contents">
            <div className={`px-2 py-1 font-mono truncate ${statusColors[status]}`}>{key}</div>
            <div className={`px-2 py-1 font-mono truncate ${status === "removed" ? "bg-red-50" : ""}`}>
              {formatValue(inputValue)}
            </div>
            <div className={`px-2 py-1 font-mono truncate ${status === "added" || status === "changed" ? "bg-green-50" : ""}`}>
              {formatValue(outputValue)}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
