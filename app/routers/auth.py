from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password, create_access_token
from app.db.session import get_db
from app.models.entities import User, Workshop
from app.models.enums import UserRole
from app.schemas.auth import RegisterCustomerIn, RegisterWorkshopIn, LoginIn
from app.schemas.common import TokenResponse

router = APIRouter(prefix='/auth', tags=['Auth'])


@router.post('/register/customer', response_model=TokenResponse)
def register_customer(payload: RegisterCustomerIn, db: Session = Depends(get_db)):
    exists = db.query(User).filter(User.email == payload.email).first()
    if exists:
        raise HTTPException(status_code=400, detail='El email ya existe')

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role=UserRole.CUSTOMER,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=create_access_token(str(user.id)))


@router.post('/register/workshop', response_model=TokenResponse)
def register_workshop(payload: RegisterWorkshopIn, db: Session = Depends(get_db)):
    exists = db.query(User).filter(User.email == payload.email).first()
    if exists:
        raise HTTPException(status_code=400, detail='El email ya existe')

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role=UserRole.WORKSHOP,
    )
    db.add(user)
    db.flush()

    workshop = Workshop(
        owner_user_id=user.id,
        business_name=payload.business_name,
        address=payload.address,
        latitude=payload.latitude,
        longitude=payload.longitude,
        capacity=payload.capacity,
        specialties=payload.specialties,
    )
    db.add(workshop)
    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=create_access_token(str(user.id)))


@router.post('/login', response_model=TokenResponse)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Credenciales inválidas')
    return TokenResponse(access_token=create_access_token(str(user.id)))
