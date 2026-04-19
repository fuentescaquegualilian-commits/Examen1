from sqlalchemy import func
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import require_roles
from app.models.entities import Incident, Payment, Workshop, Technician
from app.models.enums import UserRole, IncidentStatus

router = APIRouter(prefix='/metrics', tags=['Metrics'])


@router.get('/dashboard')
def dashboard(db: Session = Depends(get_db), current_user = Depends(require_roles(UserRole.ADMIN, UserRole.WORKSHOP))):
    return {
        'total_incidents': db.query(func.count(Incident.id)).scalar(),
        'pending_incidents': db.query(func.count(Incident.id)).filter(Incident.status.in_([IncidentStatus.PENDING, IncidentStatus.ASSIGNED, IncidentStatus.ACCEPTED])).scalar(),
        'completed_incidents': db.query(func.count(Incident.id)).filter(Incident.status == IncidentStatus.COMPLETED).scalar(),
        'total_payments': float(db.query(func.coalesce(func.sum(Payment.amount), 0)).scalar() or 0),
        'total_commissions': float(db.query(func.coalesce(func.sum(Payment.platform_commission_amount), 0)).scalar() or 0),
        'total_workshops': db.query(func.count(Workshop.id)).scalar(),
        'total_technicians': db.query(func.count(Technician.id)).scalar(),
        'by_category': [
            {'category': str(row[0]), 'count': row[1]}
            for row in db.query(Incident.category, func.count(Incident.id)).group_by(Incident.category).all()
        ],
    }
