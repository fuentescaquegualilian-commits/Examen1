from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import require_roles
from app.models.entities import User, Incident, Payment, IncidentHistory, IncidentAssignment, Workshop
from app.models.enums import UserRole, PaymentStatus, IncidentStatus
from app.schemas.payments import PaymentCreate, PaymentOut
from app.services.notification_service import push_notification
from app.services.payment_service import calculate_commission

router = APIRouter(prefix='/payments', tags=['Payments'])


@router.post('/incident/{incident_id}', response_model=PaymentOut)
async def create_payment(incident_id: int, payload: PaymentCreate, db: Session = Depends(get_db), current_user: User = Depends(require_roles(UserRole.CUSTOMER))):
    incident = db.query(Incident).filter(Incident.id == incident_id, Incident.customer_id == current_user.id).first()
    if not incident:
        raise HTTPException(status_code=404, detail='Incidente no encontrado')

    commission, net = calculate_commission(payload.amount)
    payment = db.query(Payment).filter(Payment.incident_id == incident.id).first()
    if not payment:
        payment = Payment(incident_id=incident.id, amount=payload.amount)
        db.add(payment)

    payment.amount = payload.amount
    payment.method = payload.method
    payment.reference = payload.reference
    payment.status = PaymentStatus.PAID
    payment.platform_commission_amount = commission
    payment.workshop_net_amount = net

    incident.status = IncidentStatus.COMPLETED
    db.add(IncidentHistory(incident_id=incident.id, status=IncidentStatus.COMPLETED, message='Pago confirmado por cliente', actor_user_id=current_user.id))
    db.commit()
    db.refresh(payment)

    selected = db.query(IncidentAssignment).filter(IncidentAssignment.incident_id == incident.id, IncidentAssignment.is_selected == True).first()  # noqa: E712
    if selected:
        workshop = db.query(Workshop).filter(Workshop.id == selected.workshop_id).first()
        if workshop:
            await push_notification(db, workshop.owner_user_id, 'Pago recibido', f'Se registró el pago del incidente #{incident.id}. Comisión plataforma: {commission}. Neto taller: {net}.')
    return payment
