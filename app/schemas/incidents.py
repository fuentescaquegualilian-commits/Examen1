from datetime import datetime
from pydantic import BaseModel
from app.schemas.common import ORMBase, HistoryItemOut


class IncidentCreatePayload(BaseModel):
    vehicle_id: int
    latitude: float
    longitude: float
    address_reference: str | None = None
    additional_text: str | None = None
    client_price: float = 0


class EvidenceOut(ORMBase):
    id: int
    incident_id: int
    type: str
    file_path: str | None = None
    content_text: str | None = None


class AssignmentOut(ORMBase):
    id: int
    workshop_id: int
    technician_id: int | None = None
    response: str
    score: float
    estimated_minutes: int | None = None
    is_selected: bool


class IncidentOut(ORMBase):
    id: int
    customer_id: int
    vehicle_id: int
    latitude: float
    longitude: float
    address_reference: str | None = None
    additional_text: str | None = None
    auto_transcription: str | None = None
    auto_summary: str | None = None
    category: str
    visible_damage: str | None = None
    priority: str
    status: str
    estimated_arrival_minutes: int | None = None
    client_price: float
    ai_confidence: float | None = None
    incident_level: str | None = None
    requires_more_info: bool
    requires_manual_review: bool
    recommended_service: str | None = None
    recommended_workshop_tags: str | None = None
    next_action: str | None = None
    clarification_message: str | None = None
    created_at: datetime
    evidences: list[EvidenceOut] = []
    history: list[HistoryItemOut] = []
    assignments: list[AssignmentOut] = []


class IncidentStatusUpdate(BaseModel):
    status: str
    message: str | None = None


class AssignmentResponseIn(BaseModel):
    response: str
