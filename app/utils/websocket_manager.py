from typing import Dict, Set
from fastapi import WebSocket
import json
import asyncio


class ConnectionManager:
    def __init__(self):
        # delivery_id -> set of websocket connections
        self.active_connections: Dict[int, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, delivery_id: int):
        await websocket.accept()
        if delivery_id not in self.active_connections:
            self.active_connections[delivery_id] = set()
        self.active_connections[delivery_id].add(websocket)

    def disconnect(self, websocket: WebSocket, delivery_id: int):
        if delivery_id in self.active_connections:
            self.active_connections[delivery_id].discard(websocket)
            if not self.active_connections[delivery_id]:
                del self.active_connections[delivery_id]

    async def broadcast_to_delivery(self, delivery_id: int, data: dict):
        """Send live location update to all watchers of a delivery."""
        if delivery_id not in self.active_connections:
            return

        message = json.dumps(data)
        dead = set()

        for connection in self.active_connections[delivery_id]:
            try:
                await connection.send_text(message)
            except Exception:
                dead.add(connection)

        for conn in dead:
            self.active_connections[delivery_id].discard(conn)

    async def send_personal_message(self, websocket: WebSocket, data: dict):
        await websocket.send_text(json.dumps(data))

    def get_active_delivery_count(self) -> int:
        return len(self.active_connections)

    def get_watchers_count(self, delivery_id: int) -> int:
        return len(self.active_connections.get(delivery_id, set()))


# Global singleton
manager = ConnectionManager()
