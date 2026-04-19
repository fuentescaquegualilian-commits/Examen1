from sqlalchemy.orm import Session

from app.models.entities import Workshop, Technician, Incident, IncidentAssignment
from app.models.enums import TechnicianAvailability, WorkshopResponse, PriorityLevel
from app.utils.geo import haversine_km, eta_minutes


def _parse_tags(raw: str | None) -> set[str]:
    if not raw:
        return set()
    return {item.strip().lower() for item in raw.split(',') if item.strip()}


def _match_specialty(recommended_tags: list[str], workshop_specialties: str | None) -> float:
    workshop_tags = _parse_tags(workshop_specialties)
    if not workshop_tags:
        return 0.3
    if not recommended_tags:
        return 0.5

    matches = sum(1 for tag in recommended_tags if tag.lower() in workshop_tags)
    if matches >= 2:
        return 1.2
    if matches == 1:
        return 0.9

    incident_map = {
        'auxilio electrico': 'bateria',
        'servicio movil de llantas': 'llantas',
        'remolque y reparacion de colision': 'choque',
        'diagnostico mecanico': 'motor',
        'cerrajeria vehicular': 'llaves',
    }
    fallback = incident_map.get((recommended_tags[0] if recommended_tags else '').lower(), '')
    return 0.6 if fallback and fallback in workshop_tags else 0.4


def generate_candidates(db: Session, incident: Incident) -> list[IncidentAssignment]:
    workshops = db.query(Workshop).filter(Workshop.is_available == True).all()  # noqa: E712
    candidates: list[IncidentAssignment] = []
    recommended_tags = [tag.strip() for tag in (incident.recommended_workshop_tags or '').split(',') if tag.strip()]

    for workshop in workshops:
        technicians = [t for t in workshop.technicians if t.availability == TechnicianAvailability.AVAILABLE]
        technician = technicians[0] if technicians else None

        ref_lat = technician.current_latitude if technician and technician.current_latitude is not None else workshop.latitude
        ref_lon = technician.current_longitude if technician and technician.current_longitude is not None else workshop.longitude
        if ref_lat is None or ref_lon is None:
            continue

        distance = haversine_km(incident.latitude, incident.longitude, ref_lat, ref_lon)
        eta = eta_minutes(distance)
        availability_score = 1.0 if technician else 0.5
        capacity_score = min(1.0, workshop.capacity / 5)
        specialty_score = _match_specialty(recommended_tags, workshop.specialties)
        priority_bonus = 0.5 if incident.priority in [PriorityLevel.HIGH, PriorityLevel.CRITICAL] else 0.2
        review_penalty = -0.25 if incident.requires_manual_review else 0
        score = round((10 / (distance + 1)) + availability_score + capacity_score + specialty_score + priority_bonus + (workshop.rating / 5) + review_penalty, 4)

        candidates.append(
            IncidentAssignment(
                incident_id=incident.id,
                workshop_id=workshop.id,
                technician_id=technician.id if technician else None,
                response=WorkshopResponse.PENDING,
                score=score,
                estimated_minutes=eta,
                is_selected=False,
            )
        )

    candidates.sort(key=lambda x: x.score, reverse=True)
    if candidates:
        candidates[0].is_selected = True
    return candidates
