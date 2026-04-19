from collections import defaultdict
from fastapi import WebSocket
from sqlalchemy.orm import Session

from app.models.entities import Notification


class ConnectionManager:
    def __init__(self):
        self.connections: dict[int, list[WebSocket]] = defaultdict(list)

    async def connect(self, user_id: int, websocket: WebSocket):
        await websocket.accept()
        self.connections[user_id].append(websocket)

    def disconnect(self, user_id: int, websocket: WebSocket):
        if user_id in self.connections and websocket in self.connections[user_id]:
            self.connections[user_id].remove(websocket)

    async def send(self, user_id: int, payload: dict):
        for socket in list(self.connections.get(user_id, [])):
            await socket.send_json(payload)


manager = ConnectionManager()


async def push_notification(db: Session, user_id: int, title: str, message: str) -> Notification:
    notification = Notification(user_id=user_id, title=title, message=message)
    db.add(notification)
    db.commit()
    db.refresh(notification)
    await manager.send(user_id, {'title': title, 'message': message, 'notification_id': notification.id})
    return notification
