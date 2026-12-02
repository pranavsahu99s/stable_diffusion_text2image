from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from backend.app.services.websockets import manager

router = APIRouter()

@router.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await manager.connect(websocket, client_id)
    try:
        while True:
            # We just listen for pings or keeping connection alive.
            # We don't expect much *input* from client over WS for now,
            # but we could handle "cancel" commands here later.
            data = await websocket.receive_text()
            # echo back or ignore
    except WebSocketDisconnect:
        manager.disconnect(client_id)
