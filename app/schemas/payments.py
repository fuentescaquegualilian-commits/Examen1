from pydantic import BaseModel
from app.schemas.common import ORMBase


class PaymentCreate(BaseModel):
    amount: float
    method: str
    reference: str | None = None


class PaymentOut(ORMBase):
    id: int
    incident_id: int
    amount: float
    status: str
    method: str | None = None
    reference: str | None = None
    platform_commission_amount: float
    workshop_net_amount: float
