import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.rule import FraudAlert
from app.models.enums import AlertStatus
from app.repositories.rule_repo import alert_repo


def get_alert_or_404(db: Session, alert_id: uuid.UUID) -> FraudAlert:
    alert = alert_repo.get_by_id(db, str(alert_id))
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Fraud alert not found"
        )
    return alert


def list_alerts(
    db: Session,
    status: Optional[str] = None,
    severity: Optional[str] = None,
    transaction_id: Optional[uuid.UUID] = None,
    skip: int = 0,
    limit: int = 50,
) -> List[FraudAlert]:
    return alert_repo.list_filtered(
        db, status=status, severity=severity, transaction_id=transaction_id, skip=skip, limit=limit
    )


def triage_alert(
    db: Session, alert_id: uuid.UUID, new_status: AlertStatus
) -> FraudAlert:
    alert = get_alert_or_404(db, alert_id)
    return alert_repo.triage(db, alert, new_status)
