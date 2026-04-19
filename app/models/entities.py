from datetime import datetime
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, Boolean, Text, Enum, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import (
    UserRole,
    IncidentCategory,
    IncidentStatus,
    PriorityLevel,
    EvidenceType,
    WorkshopResponse,
    PaymentStatus,
    TechnicianAvailability,
)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class User(Base, TimestampMixin):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(150), unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    vehicles = relationship('Vehicle', back_populates='owner')
    workshop = relationship('Workshop', back_populates='owner', uselist=False)
    technician = relationship('Technician', back_populates='user', uselist=False)
    incidents = relationship('Incident', back_populates='customer')


class Workshop(Base, TimestampMixin):
    __tablename__ = 'workshops'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), unique=True)
    business_name: Mapped[str] = mapped_column(String(150), index=True)
    address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    capacity: Mapped[int] = mapped_column(Integer, default=1)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    specialties: Mapped[str | None] = mapped_column(String(255), nullable=True)
    rating: Mapped[float] = mapped_column(Float, default=5.0)

    owner = relationship('User', back_populates='workshop')
    technicians = relationship('Technician', back_populates='workshop')
    assignments = relationship('IncidentAssignment', back_populates='workshop')


class Technician(Base, TimestampMixin):
    __tablename__ = 'technicians'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), unique=True)
    workshop_id: Mapped[int] = mapped_column(ForeignKey('workshops.id'))
    current_latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    availability: Mapped[TechnicianAvailability] = mapped_column(Enum(TechnicianAvailability), default=TechnicianAvailability.AVAILABLE)
    specialties: Mapped[str | None] = mapped_column(String(255), nullable=True)

    user = relationship('User', back_populates='technician')
    workshop = relationship('Workshop', back_populates='technicians')
    assignments = relationship('IncidentAssignment', back_populates='technician')


class Vehicle(Base, TimestampMixin):
    __tablename__ = 'vehicles'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    plate: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    brand: Mapped[str] = mapped_column(String(80))
    model: Mapped[str] = mapped_column(String(80))
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    color: Mapped[str | None] = mapped_column(String(50), nullable=True)

    owner = relationship('User', back_populates='vehicles')
    incidents = relationship('Incident', back_populates='vehicle')


class Incident(Base, TimestampMixin):
    __tablename__ = 'incidents'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey('vehicles.id'), index=True)
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    address_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    additional_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    auto_transcription: Mapped[str | None] = mapped_column(Text, nullable=True)
    auto_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[IncidentCategory] = mapped_column(Enum(IncidentCategory), default=IncidentCategory.OTHER)
    visible_damage: Mapped[str | None] = mapped_column(Text, nullable=True)
    priority: Mapped[PriorityLevel] = mapped_column(Enum(PriorityLevel), default=PriorityLevel.MEDIUM)
    status: Mapped[IncidentStatus] = mapped_column(Enum(IncidentStatus), default=IncidentStatus.PENDING, index=True)
    estimated_arrival_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    client_price: Mapped[float] = mapped_column(Float, default=0)
    ai_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    incident_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    requires_more_info: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_manual_review: Mapped[bool] = mapped_column(Boolean, default=False)
    recommended_service: Mapped[str | None] = mapped_column(String(120), nullable=True)
    recommended_workshop_tags: Mapped[str | None] = mapped_column(String(255), nullable=True)
    next_action: Mapped[str | None] = mapped_column(String(255), nullable=True)
    clarification_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    customer = relationship('User', back_populates='incidents')
    vehicle = relationship('Vehicle', back_populates='incidents')
    evidences = relationship('Evidence', back_populates='incident', cascade='all, delete-orphan')
    history = relationship('IncidentHistory', back_populates='incident', cascade='all, delete-orphan')
    assignments = relationship('IncidentAssignment', back_populates='incident', cascade='all, delete-orphan')
    payment = relationship('Payment', back_populates='incident', uselist=False)


class Evidence(Base, TimestampMixin):
    __tablename__ = 'evidences'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey('incidents.id'))
    type: Mapped[EvidenceType] = mapped_column(Enum(EvidenceType))
    file_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    incident = relationship('Incident', back_populates='evidences')


class IncidentHistory(Base, TimestampMixin):
    __tablename__ = 'incident_history'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey('incidents.id'), index=True)
    status: Mapped[IncidentStatus] = mapped_column(Enum(IncidentStatus))
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)

    incident = relationship('Incident', back_populates='history')


class IncidentAssignment(Base, TimestampMixin):
    __tablename__ = 'incident_assignments'
    __table_args__ = (UniqueConstraint('incident_id', 'workshop_id', name='uq_incident_workshop'),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey('incidents.id'))
    workshop_id: Mapped[int] = mapped_column(ForeignKey('workshops.id'))
    technician_id: Mapped[int | None] = mapped_column(ForeignKey('technicians.id'), nullable=True)
    response: Mapped[WorkshopResponse] = mapped_column(Enum(WorkshopResponse), default=WorkshopResponse.PENDING)
    score: Mapped[float] = mapped_column(Float, default=0)
    estimated_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_selected: Mapped[bool] = mapped_column(Boolean, default=False)

    incident = relationship('Incident', back_populates='assignments')
    workshop = relationship('Workshop', back_populates='assignments')
    technician = relationship('Technician', back_populates='assignments')


class Payment(Base, TimestampMixin):
    __tablename__ = 'payments'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey('incidents.id'), unique=True)
    amount: Mapped[float] = mapped_column(Float)
    status: Mapped[PaymentStatus] = mapped_column(Enum(PaymentStatus), default=PaymentStatus.PENDING)
    method: Mapped[str | None] = mapped_column(String(50), nullable=True)
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    platform_commission_amount: Mapped[float] = mapped_column(Float, default=0)
    workshop_net_amount: Mapped[float] = mapped_column(Float, default=0)

    incident = relationship('Incident', back_populates='payment')


class Notification(Base, TimestampMixin):
    __tablename__ = 'notifications'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    title: Mapped[str] = mapped_column(String(150))
    message: Mapped[str] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)


class Metric(Base, TimestampMixin):
    __tablename__ = 'metrics'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    value: Mapped[float] = mapped_column(Float, default=0)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)
