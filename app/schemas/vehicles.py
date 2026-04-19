from pydantic import BaseModel
from app.schemas.common import ORMBase


class VehicleCreate(BaseModel):
    plate: str
    brand: str
    model: str
    year: int | None = None
    color: str | None = None


class VehicleOut(ORMBase):
    id: int
    owner_id: int
    plate: str
    brand: str
    model: str
    year: int | None = None
    color: str | None = None
