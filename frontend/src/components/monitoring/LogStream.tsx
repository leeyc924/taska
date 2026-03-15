import { useEffect, useRef } from "react";
import type { WsMessage } from "../../types";

interface LogStreamProps {
  messages: WsMessage[];
}

const eventColorClass: Record<string, string> = {
  info: "text-[#94A3B8]",
  success: "text-[#4ADE80]",
  warning: "text-[#FBBF24]",
  agent: "text-[#A78BFA]",
};

function getColorClass(event: string): string {
  return eventColorClass[event] ?? "text-[#94A3B8]";
}

function formatTimestamp(iso: string): string {
  try {
    const d = new Date(iso);
    return d.toLocaleTimeString([], { hour12: false, hour: "2-digit", minute: "2-digit", second: "2-digit" });
  } catch {
    return iso;
  }
}

function messageText(msg: WsMessage): string {
  if (typeof msg.data["message"] === "string") return msg.data["message"];
  return JSON.stringify(msg.data);
}

export function LogStream({ messages }: LogStreamProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div className="bg-[#1E293B] rounded-lg p-3 font-mono text-xs max-h-[200px] overflow-y-auto">
      {messages.length === 0 ? (
        <span className="text-[#94A3B8]">Waiting for logs…</span>
      ) : (
        messages.map((msg, idx) => (
          <div key={idx} className={`leading-5 ${getColorClass(msg.event)}`}>
            <span className="text-[#475569] mr-2">[{formatTimestamp(msg.timestamp)}]</span>
            <span>{messageText(msg)}</span>
          </div>
        ))
      )}
      <div ref={bottomRef} />
    </div>
  );
}
