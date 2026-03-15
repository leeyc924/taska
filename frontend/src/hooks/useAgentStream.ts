import { useMemo } from "react";
import { useWebSocket } from "./useWebSocket";
import type { WsMessage } from "../types";

interface AgentStream {
  messages: WsMessage[];
  logs: WsMessage[];
  stepUpdates: WsMessage[];
  subAgentEvents: WsMessage[];
  isConnected: boolean;
}

export function useAgentStream(runId: string | null): AgentStream {
  const wsUrl = runId ? `ws://${window.location.host}/ws/workflow-runs/${runId}` : null;
  const { messages, isConnected } = useWebSocket(wsUrl);

  const categorized = useMemo(() => {
    const logs: WsMessage[] = [];
    const stepUpdates: WsMessage[] = [];
    const subAgentEvents: WsMessage[] = [];

    for (const msg of messages) {
      switch (msg.event) {
        case "log_line":
          logs.push(msg);
          break;
        case "step_started":
        case "step_completed":
        case "step_failed":
        case "context_updated":
          stepUpdates.push(msg);
          break;
        case "sub_agent_spawned":
        case "sub_agent_completed":
          subAgentEvents.push(msg);
          break;
        default:
          logs.push(msg);
      }
    }

    return { logs, stepUpdates, subAgentEvents };
  }, [messages]);

  return { messages, ...categorized, isConnected };
}
