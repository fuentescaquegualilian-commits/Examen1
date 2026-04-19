from app.schemas.common import ORMBase


class NotificationOut(ORMBase):
    id: int
    user_id: int
    title: str
    message: str
    is_read: bool
