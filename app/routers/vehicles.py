from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import get_current_user, require_roles
from app.models.entities import User, Vehicle
from app.models.enums import UserRole
from app.schemas.vehicles import VehicleCreate, VehicleOut

router = APIRouter(prefix='/vehicles', tags=['Vehicles'])


@router.post('', response_model=VehicleOut)
def create_vehicle(payload: VehicleCreate, db: Session = Depends(get_db), current_user: User = Depends(require_roles(UserRole.CUSTOMER))):
    exists = db.query(Vehicle).filter(Vehicle.plate == payload.plate).first()
    if exists:
        raise HTTPException(status_code=400, detail='La placa ya existe')
    vehicle = Vehicle(owner_id=current_user.id, **payload.model_dump())
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return vehicle


@router.get('', response_model=list[VehicleOut])
def list_vehicles(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Vehicle).filter(Vehicle.owner_id == current_user.id).all()
