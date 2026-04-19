from enum import Enum


class UserRole(str, Enum):
    CUSTOMER = 'CUSTOMER'
    WORKSHOP = 'WORKSHOP'
    TECHNICIAN = 'TECHNICIAN'
    ADMIN = 'ADMIN'


class IncidentCategory(str, Enum):
    BATTERY = 'BATTERY'
    TIRE = 'TIRE'
    ACCIDENT = 'ACCIDENT'
    ENGINE = 'ENGINE'
    KEYS = 'KEYS'
    OVERHEATING = 'OVERHEATING'
    OTHER = 'OTHER'


class IncidentStatus(str, Enum):
    PENDING = 'PENDING'
    ASSIGNED = 'ASSIGNED'
    ACCEPTED = 'ACCEPTED'
    ON_THE_WAY = 'ON_THE_WAY'
    IN_PROGRESS = 'IN_PROGRESS'
    ATTENDED = 'ATTENDED'
    COMPLETED = 'COMPLETED'
    CANCELLED = 'CANCELLED'
    REJECTED = 'REJECTED'


class PriorityLevel(str, Enum):
    LOW = 'LOW'
    MEDIUM = 'MEDIUM'
    HIGH = 'HIGH'
    CRITICAL = 'CRITICAL'


class EvidenceType(str, Enum):
    IMAGE = 'IMAGE'
    AUDIO = 'AUDIO'
    TEXT = 'TEXT'


class WorkshopResponse(str, Enum):
    PENDING = 'PENDING'
    ACCEPTED = 'ACCEPTED'
    REJECTED = 'REJECTED'


class PaymentStatus(str, Enum):
    PENDING = 'PENDING'
    PAID = 'PAID'
    FAILED = 'FAILED'


class TechnicianAvailability(str, Enum):
    AVAILABLE = 'AVAILABLE'
    BUSY = 'BUSY'
    OFFLINE = 'OFFLINE'
