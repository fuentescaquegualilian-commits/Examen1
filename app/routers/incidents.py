from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session, joinedload

from app.db.session import get_db
from app.deps import get_current_user, require_roles
from app.models.entities import User, Vehicle, Incident, Evidence, IncidentHistory, Workshop, IncidentAssignment, Technician
from app.models.enums import UserRole, EvidenceType, IncidentStatus, WorkshopResponse
from app.schemas.incidents import IncidentOut, IncidentStatusUpdate, AssignmentResponseIn
from app.services.ai_service import run_ai_pipeline
from app.services.assignment_service import generate_candidates
from app.services.notification_service import push_notification
from app.utils.files import save_upload

router = APIRouter(prefix='/incidents', tags=['Incidents'])


def _incident_query(db: Session):
    return db.query(Incident).options(
        joinedload(Incident.evidences),
        joinedload(Incident.history),
        joinedload(Incident.assignments),
    )


@router.post('', response_model=IncidentOut)
async def create_incident(
    vehicle_id: int = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    address_reference: str | None = Form(None),
    additional_text: str | None = Form(None),
    client_price: float = Form(0),
    audio: UploadFile | None = File(None),
    images: list[UploadFile] | None = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
):
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id, Vehicle.owner_id == current_user.id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail='Vehículo no encontrado')

    audio_path = save_upload(audio, 'audios') if audio else None
    image_paths = [save_upload(image, 'images') for image in images] if images else []

    ai_result = run_ai_pipeline(
        additional_text=additional_text,
        audio_path=audio_path,
        image_paths=image_paths,
        address_reference=address_reference,
        latitude=latitude,
        longitude=longitude,
    )

    incident = Incident(
        customer_id=current_user.id,
        vehicle_id=vehicle.id,
        latitude=latitude,
        longitude=longitude,
        address_reference=address_reference,
        additional_text=additional_text,
        auto_transcription=ai_result['transcription'],
        auto_summary=ai_result['summary'],
        category=ai_result['category'],
        visible_damage=ai_result['visible_damage'],
        priority=ai_result['priority'],
        status=IncidentStatus.PENDING,
        client_price=client_price,
        ai_confidence=ai_result['confidence'],
        incident_level=ai_result['incident_level'],
        requires_more_info=ai_result['requires_more_info'],
        requires_manual_review=ai_result['requires_manual_review'],
        recommended_service=ai_result['recommended_service'],
        recommended_workshop_tags=','.join(ai_result['recommended_workshop_tags']),
        next_action=ai_result['next_action'],
        clarification_message=ai_result['clarification_message'],
    )
    db.add(incident)
    db.flush()

    if additional_text:
        db.add(Evidence(incident_id=incident.id, type=EvidenceType.TEXT, content_text=additional_text))
    if audio_path:
        db.add(Evidence(incident_id=incident.id, type=EvidenceType.AUDIO, file_path=audio_path, content_text=ai_result['transcription']))
    for image_path in image_paths:
        db.add(Evidence(incident_id=incident.id, type=EvidenceType.IMAGE, file_path=image_path))

    db.add(IncidentHistory(incident_id=incident.id, status=IncidentStatus.PENDING, message='Incidente creado', actor_user_id=current_user.id))
    if ai_result['requires_more_info']:
        db.add(IncidentHistory(
            incident_id=incident.id,
            status=IncidentStatus.PENDING,
            message=ai_result['clarification_message'] or 'Se requiere más información para clasificar el incidente.',
            actor_user_id=current_user.id,
        ))
    db.commit()

    incident = _incident_query(db).filter(Incident.id == incident.id).first()

    candidates = generate_candidates(db, incident)
    if candidates:
        for candidate in candidates:
            db.add(candidate)
        incident.status = IncidentStatus.ASSIGNED
        incident.estimated_arrival_minutes = candidates[0].estimated_minutes
        db.add(IncidentHistory(incident_id=incident.id, status=IncidentStatus.ASSIGNED, message='Candidatos generados automáticamente', actor_user_id=current_user.id))
        db.commit()

        selected = candidates[0]
        workshop = db.query(Workshop).filter(Workshop.id == selected.workshop_id).first()
        if workshop:
            await push_notification(
                db,
                workshop.owner_user_id,
                'Nueva emergencia disponible',
                f'Incidente #{incident.id} candidato principal. Servicio sugerido: {incident.recommended_service or "revisión general"}.',
            )
            if selected.technician_id:
                tech = db.query(Technician).filter(Technician.id == selected.technician_id).first()
                if tech:
                    await push_notification(db, tech.user_id, 'Posible asistencia', f'Fuiste sugerido para el incidente #{incident.id}.')

        customer_message = f'Tu incidente #{incident.id} fue registrado y está en proceso de asignación.'
        if ai_result['requires_more_info'] and ai_result['clarification_message']:
            customer_message += f' {ai_result["clarification_message"]}'
        await push_notification(db, current_user.id, 'Solicitud registrada', customer_message)

    db.refresh(incident)
    return _incident_query(db).filter(Incident.id == incident.id).first()


@router.get('/mine', response_model=list[IncidentOut])
def list_my_incidents(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = _incident_query(db)
    if current_user.role == UserRole.CUSTOMER:
        return query.filter(Incident.customer_id == current_user.id).order_by(Incident.id.desc()).all()
    if current_user.role == UserRole.WORKSHOP:
        workshop = db.query(Workshop).filter(Workshop.owner_user_id == current_user.id).first()
        if not workshop:
            return []
        return query.join(Incident.assignments).filter(IncidentAssignment.workshop_id == workshop.id).order_by(Incident.id.desc()).all()
    if current_user.role == UserRole.TECHNICIAN:
        technician = db.query(Technician).filter(Technician.user_id == current_user.id).first()
        if not technician:
            return []
        return query.join(Incident.assignments).filter(IncidentAssignment.technician_id == technician.id).order_by(Incident.id.desc()).all()
    return query.order_by(Incident.id.desc()).all()


@router.get('/available', response_model=list[IncidentOut])
def available_for_workshops(db: Session = Depends(get_db), current_user: User = Depends(require_roles(UserRole.WORKSHOP))):
    workshop = db.query(Workshop).filter(Workshop.owner_user_id == current_user.id).first()
    if not workshop:
        raise HTTPException(status_code=404, detail='Taller no encontrado')
    return _incident_query(db).join(Incident.assignments).filter(IncidentAssignment.workshop_id == workshop.id).order_by(Incident.id.desc()).all()


@router.get('/{incident_id}', response_model=IncidentOut)
def get_incident(incident_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    incident = _incident_query(db).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail='Incidente no encontrado')
    return incident


@router.post('/{incident_id}/assignments/respond', response_model=IncidentOut)
async def respond_assignment(incident_id: int, payload: AssignmentResponseIn, db: Session = Depends(get_db), current_user: User = Depends(require_roles(UserRole.WORKSHOP))):
    workshop = db.query(Workshop).filter(Workshop.owner_user_id == current_user.id).first()
    if not workshop:
        raise HTTPException(status_code=404, detail='Taller no encontrado')

    assignment = db.query(IncidentAssignment).filter(
        IncidentAssignment.incident_id == incident_id,
        IncidentAssignment.workshop_id == workshop.id,
    ).first()
    if not assignment:
        raise HTTPException(status_code=404, detail='Asignación no encontrada para este taller')

    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    response = WorkshopResponse(payload.response)
    assignment.response = response

    if response == WorkshopResponse.ACCEPTED:
        incident.status = IncidentStatus.ACCEPTED
        incident.estimated_arrival_minutes = assignment.estimated_minutes
        for other in db.query(IncidentAssignment).filter(IncidentAssignment.incident_id == incident_id).all():
            other.is_selected = other.id == assignment.id
        db.add(IncidentHistory(incident_id=incident.id, status=IncidentStatus.ACCEPTED, message=f'Taller {workshop.business_name} aceptó la solicitud', actor_user_id=current_user.id))
        await push_notification(db, incident.customer_id, 'Taller asignado', f'El taller {workshop.business_name} aceptó tu solicitud para el incidente #{incident.id}.')
    else:
        db.add(IncidentHistory(incident_id=incident.id, status=incident.status, message=f'Taller {workshop.business_name} rechazó la solicitud', actor_user_id=current_user.id))

    db.commit()
    return _incident_query(db).filter(Incident.id == incident_id).first()


@router.patch('/{incident_id}/status', response_model=IncidentOut)
async def update_status(incident_id: int, payload: IncidentStatusUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail='Incidente no encontrado')

    allowed_roles = {UserRole.WORKSHOP, UserRole.TECHNICIAN, UserRole.ADMIN}
    if current_user.role not in allowed_roles:
        raise HTTPException(status_code=403, detail='No autorizado para actualizar estado')

    incident.status = IncidentStatus(payload.status)
    db.add(IncidentHistory(incident_id=incident.id, status=incident.status, message=payload.message, actor_user_id=current_user.id))
    db.commit()
    db.refresh(incident)

    await push_notification(db, incident.customer_id, 'Actualización del servicio', f'Incidente #{incident.id} actualizado a estado {incident.status.value}.')
    return _incident_query(db).filter(Incident.id == incident_id).first()
