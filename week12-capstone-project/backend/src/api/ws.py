"""WebSocket endpoints for live Kanban updates, doc collaboration, and user notifications."""

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
import jwt

from services.websocket_manager import ws_manager
from utils.security import decode_token

router = APIRouter(tags=["WebSockets"])


@router.websocket("/ws/projects/{project_id}")
async def project_ws(
    websocket: WebSocket,
    project_id: int,
    token: str | None = Query(default=None),
) -> None:
    """Real-time project room channel."""
    if token:
        try:
            decode_token(token, expected_type="access")
        except jwt.PyJWTError:
            await websocket.close(code=4401)
            return

    await ws_manager.connect_project(project_id, websocket)
    await websocket.send_json({"event": "connected", "project_id": project_id})
    try:
        while True:
            data = await websocket.receive_json()
            # Relay collaborative ping/cursor/typing payloads to peers
            await ws_manager.broadcast_project(project_id, data)
    except WebSocketDisconnect:
        ws_manager.disconnect_project(project_id, websocket)


@router.websocket("/ws/notifications")
async def notifications_ws(
    websocket: WebSocket,
    token: str = Query(...),
) -> None:
    """Real-time per-user notification stream."""
    try:
        payload = decode_token(token, expected_type="access")
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        await websocket.close(code=4401)
        return

    await ws_manager.connect_user(user_id, websocket)
    await websocket.send_json({"event": "notifications_connected", "user_id": user_id})
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect_user(user_id, websocket)

