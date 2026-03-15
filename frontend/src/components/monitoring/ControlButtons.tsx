import { useState } from "react";
import { Pause, Play, Square, Zap, Send } from "lucide-react";
import { Button } from "../ui/Button";
import type { RunStatus } from "../../types";

interface ControlButtonsProps {
  runId: string;
  status: RunStatus;
  onPause: () => void;
  onStop: () => void;
  onInject: (message: string) => void;
}

export function ControlButtons({
  runId: _runId,
  status,
  onPause,
  onStop,
  onInject,
}: ControlButtonsProps) {
  const [showInject, setShowInject] = useState(false);
  const [injectText, setInjectText] = useState("");

  const isRunning = status === "running";
  const isPaused = status === "paused";
  const isActive = isRunning || isPaused;

  function handleInjectSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = injectText.trim();
    if (!trimmed) return;
    onInject(trimmed);
    setInjectText("");
    setShowInject(false);
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        {/* Pause / Resume */}
        <Button
          variant="warning"
          size="sm"
          disabled={!isActive}
          onClick={onPause}
        >
          {isPaused ? (
            <>
              <Play size={14} /> Resume
            </>
          ) : (
            <>
              <Pause size={14} /> Pause
            </>
          )}
        </Button>

        {/* Stop */}
        <Button
          variant="danger"
          size="sm"
          disabled={!isActive}
          onClick={onStop}
        >
          <Square size={14} /> Stop
        </Button>

        {/* Inject */}
        <Button
          variant="primary"
          size="sm"
          onClick={() => setShowInject((v) => !v)}
        >
          <Zap size={14} /> Inject
        </Button>
      </div>

      {/* Inline inject form */}
      {showInject && (
        <form onSubmit={handleInjectSubmit} className="flex items-center gap-2">
          <input
            type="text"
            value={injectText}
            onChange={(e) => setInjectText(e.target.value)}
            placeholder="Inject a message into the run…"
            autoFocus
            className="flex-1 border border-border rounded-lg px-3 py-1.5 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary"
          />
          <Button type="submit" size="sm" disabled={!injectText.trim()}>
            <Send size={14} /> Send
          </Button>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => {
              setShowInject(false);
              setInjectText("");
            }}
          >
            Cancel
          </Button>
        </form>
      )}
    </div>
  );
}
