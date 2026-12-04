"""Real-time WebSocket connection manager for projects and user notifications."""

from collections import defaultdict
from typing import Any, Dict, Set

from fastapi import WebSocket


class ConnectionManager:
    """Manages active WebSocket connections grouped by project room and user ID."""

    def __init__(self) -> None:
        self.project_rooms: Dict[int, Set[WebSocket]] = defaultdict(set)
        self.user_sockets: Dict[int, Set[WebSocket]] = defaultdict(set)

    async def connect_project(self, project_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self.project_rooms[project_id].add(websocket)

    def disconnect_project(self, project_id: int, websocket: WebSocket) -> None:
        self.project_rooms[project_id].discard(websocket)

    async def connect_user(self, user_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self.user_sockets[user_id].add(websocket)

    def disconnect_user(self, user_id: int, websocket: WebSocket) -> None:
        self.user_sockets[user_id].discard(websocket)

    async def broadcast_project(self, project_id: int, payload: Dict[str, Any]) -> None:
        """Broadcast an event payload to all clients connected to a project room."""
        dead: list[WebSocket] = []
        for ws in list(self.project_rooms.get(project_id, set())):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_project(project_id, ws)

    async def send_to_user(self, user_id: int, payload: Dict[str, Any]) -> None:
        """Deliver a real-time notification payload to a specific user."""
        dead: list[WebSocket] = []
        for ws in list(self.user_sockets.get(user_id, set())):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_user(user_id, ws)


ws_manager = ConnectionManager()

