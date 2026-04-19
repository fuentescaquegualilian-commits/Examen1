from pydantic import BaseModel, EmailStr


class RegisterCustomerIn(BaseModel):
    full_name: str
    email: EmailStr
    phone: str | None = None
    password: str


class RegisterWorkshopIn(BaseModel):
    full_name: str
    email: EmailStr
    phone: str | None = None
    password: str
    business_name: str
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    capacity: int = 1
    specialties: str | None = None


class LoginIn(BaseModel):
    email: EmailStr
    password: str
