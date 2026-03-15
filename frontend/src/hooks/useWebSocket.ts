import { useEffect, useRef, useState, useCallback } from "react";
import type { WsMessage } from "../types";

interface UseWebSocketReturn {
  messages: WsMessage[];
  isConnected: boolean;
  send: (data: unknown) => void;
}

export function useWebSocket(url: string | null): UseWebSocketReturn {
  const [messages, setMessages] = useState<WsMessage[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<number | undefined>(undefined);

  const send = useCallback((data: unknown) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data));
    }
  }, []);

  useEffect(() => {
    if (!url) return;

    function connect() {
      const ws = new WebSocket(url!);
      wsRef.current = ws;

      ws.onopen = () => setIsConnected(true);
      ws.onclose = () => {
        setIsConnected(false);
        // Auto-reconnect after 3 seconds
        reconnectTimeoutRef.current = window.setTimeout(connect, 3000);
      };
      ws.onerror = () => ws.close();
      ws.onmessage = (event) => {
        try {
          const msg: WsMessage = JSON.parse(event.data);
          setMessages((prev) => [...prev, msg]);
        } catch {
          // ignore non-JSON messages
        }
      };
    }

    connect();

    return () => {
      clearTimeout(reconnectTimeoutRef.current);
      wsRef.current?.close();
    };
  }, [url]);

  return { messages, isConnected, send };
}
