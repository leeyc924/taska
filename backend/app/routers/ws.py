import uuid
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.services.connection_manager import manager

router = APIRouter()


@router.websocket("/ws/workflow-runs/{run_id}")
async def workflow_run_ws(websocket: WebSocket, run_id: uuid.UUID):
    run_id_str = str(run_id)
    await manager.connect(run_id_str, websocket)
    try:
        while True:
            # Keep connection alive, receive any client messages
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(run_id_str, websocket)
