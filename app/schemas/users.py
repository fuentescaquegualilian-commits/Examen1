from datetime import datetime
from pydantic import BaseModel, EmailStr
from app.schemas.common import ORMBase


class UserOut(ORMBase):
    id: int
    full_name: str
    email: EmailStr
    phone: str | None = None
    role: str
    is_active: bool
    created_at: datetime
