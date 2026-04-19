from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import get_db
from app.deps import require_roles, get_current_user
from app.models.entities import User, Workshop, Technician
from app.models.enums import UserRole, TechnicianAvailability
from app.schemas.workshops import WorkshopOut, TechnicianCreate, TechnicianOut, TechnicianLocationUpdate

router = APIRouter(prefix='/workshops', tags=['Workshops'])


@router.get('/mine', response_model=WorkshopOut)
def get_my_workshop(db: Session = Depends(get_db), current_user: User = Depends(require_roles(UserRole.WORKSHOP))):
    workshop = db.query(Workshop).filter(Workshop.owner_user_id == current_user.id).first()
    if not workshop:
        raise HTTPException(status_code=404, detail='Taller no encontrado')
    return workshop


@router.post('/technicians', response_model=TechnicianOut)
def create_technician(payload: TechnicianCreate, db: Session = Depends(get_db), current_user: User = Depends(require_roles(UserRole.WORKSHOP))):
    workshop = db.query(Workshop).filter(Workshop.owner_user_id == current_user.id).first()
    if not workshop:
        raise HTTPException(status_code=404, detail='Taller no encontrado')

    exists = db.query(User).filter(User.email == payload.email).first()
    if exists:
        raise HTTPException(status_code=400, detail='Email ya registrado')

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role=UserRole.TECHNICIAN,
    )
    db.add(user)
    db.flush()

    technician = Technician(
        user_id=user.id,
        workshop_id=workshop.id,
        availability=TechnicianAvailability.AVAILABLE,
        specialties=payload.specialties,
    )
    db.add(technician)
    db.commit()
    db.refresh(technician)
    return technician


@router.get('/technicians', response_model=list[TechnicianOut])
def list_technicians(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role == UserRole.WORKSHOP:
        workshop = db.query(Workshop).filter(Workshop.owner_user_id == current_user.id).first()
        return db.query(Technician).filter(Technician.workshop_id == workshop.id).all() if workshop else []
    if current_user.role == UserRole.TECHNICIAN:
        tech = db.query(Technician).filter(Technician.user_id == current_user.id).first()
        return [tech] if tech else []
    raise HTTPException(status_code=403, detail='No autorizado')


@router.patch('/technicians/me/location', response_model=TechnicianOut)
def update_my_location(payload: TechnicianLocationUpdate, db: Session = Depends(get_db), current_user: User = Depends(require_roles(UserRole.TECHNICIAN))):
    technician = db.query(Technician).filter(Technician.user_id == current_user.id).first()
    if not technician:
        raise HTTPException(status_code=404, detail='Técnico no encontrado')
    technician.current_latitude = payload.latitude
    technician.current_longitude = payload.longitude
    if payload.availability:
        technician.availability = TechnicianAvailability(payload.availability)
    db.commit()
    db.refresh(technician)
    return technician
