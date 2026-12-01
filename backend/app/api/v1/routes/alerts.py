import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_analyst_or_above
from app.models.user import User
from app.schemas.alert import FraudAlertRead, FraudAlertTriageRequest
from app.services import alert_service

router = APIRouter(prefix="/alerts", tags=["Fraud Alerts"])


@router.get(
    "/",
    response_model=List[FraudAlertRead],
    summary="List fraud alerts with optional filtering",
)
def list_alerts(
    status: Optional[str] = Query(None, description="Filter by status (NEW, IN_TRIAGE, ESCALATED_TO_CASE, etc.)"),
    severity: Optional[str] = Query(None, description="Filter by severity (LOW, MEDIUM, HIGH, CRITICAL)"),
    transaction_id: Optional[uuid.UUID] = Query(None, description="Filter by transaction ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> List[FraudAlertRead]:
    alerts = alert_service.list_alerts(
        db, status=status, severity=severity, transaction_id=transaction_id, skip=skip, limit=limit
    )
    return [FraudAlertRead.model_validate(a) for a in alerts]


@router.get(
    "/{alert_id}",
    response_model=FraudAlertRead,
    summary="Get fraud alert details by ID",
)
def get_alert(
    alert_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> FraudAlertRead:
    alert = alert_service.get_alert_or_404(db, alert_id)
    return FraudAlertRead.model_validate(alert)


@router.post(
    "/{alert_id}/triage",
    response_model=FraudAlertRead,
    summary="Triage a fraud alert (update status)",
)
def triage_alert(
    alert_id: uuid.UUID,
    payload: FraudAlertTriageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> FraudAlertRead:
    alert = alert_service.triage_alert(db, alert_id, payload.status)
    return FraudAlertRead.model_validate(alert)
