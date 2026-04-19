from pydantic import BaseModel, EmailStr
from app.schemas.common import ORMBase


class WorkshopOut(ORMBase):
    id: int
    owner_user_id: int
    business_name: str
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    capacity: int
    is_available: bool
    specialties: str | None = None
    rating: float


class TechnicianCreate(BaseModel):
    full_name: str
    email: EmailStr
    phone: str | None = None
    password: str
    specialties: str | None = None


class TechnicianLocationUpdate(BaseModel):
    latitude: float
    longitude: float
    availability: str | None = None


class TechnicianOut(ORMBase):
    id: int
    user_id: int
    workshop_id: int
    current_latitude: float | None = None
    current_longitude: float | None = None
    availability: str
    specialties: str | None = None
