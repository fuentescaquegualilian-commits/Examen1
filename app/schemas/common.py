from datetime import datetime
from pydantic import BaseModel, ConfigDict


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    message: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'


class LatLng(BaseModel):
    latitude: float
    longitude: float


class HistoryItemOut(ORMBase):
    id: int
    status: str
    message: str | None = None
    actor_user_id: int | None = None
    created_at: datetime
