from fastapi import WebSocket


class ConnectionManager:
    """Manages WebSocket connections per workflow run."""

    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = {}

    async def connect(self, run_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        if run_id not in self._connections:
            self._connections[run_id] = set()
        self._connections[run_id].add(websocket)

    def disconnect(self, run_id: str, websocket: WebSocket) -> None:
        if run_id in self._connections:
            self._connections[run_id].discard(websocket)
            if not self._connections[run_id]:
                del self._connections[run_id]

    async def broadcast(self, run_id: str, message: dict) -> None:
        """Broadcast a message to all connections for a run."""
        if run_id not in self._connections:
            return
        dead: list[WebSocket] = []
        for ws in self._connections[run_id]:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._connections[run_id].discard(ws)


# Singleton instance
manager = ConnectionManager()
