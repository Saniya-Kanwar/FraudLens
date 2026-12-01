import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_active_user, require_analyst_or_above
from app.models.user import User
from app.schemas.transaction import (
    TransactionCreate,
    TransactionRead,
    TransactionIngestResponse,
    AlertSummary,
)
from app.services import transaction_service

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.post(
    "/",
    response_model=TransactionIngestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest a new transaction and evaluate fraud rules",
)
def ingest_transaction(
    payload: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> TransactionIngestResponse:
    tx, alerts, ml_pred, agg_score, risk_lvl = transaction_service.ingest_transaction(db, payload)
    return TransactionIngestResponse(
        transaction=TransactionRead.model_validate(tx),
        alerts=[AlertSummary.model_validate(a) for a in alerts],
        fraud_detected=len(alerts) > 0,
        ml_prediction=ml_pred,
        aggregate_risk_score=agg_score,
        risk_level=risk_lvl,
    )


@router.get(
    "/",
    response_model=List[TransactionRead],
    summary="List transactions with optional filtering",
)
def list_transactions(
    account_id: Optional[str] = Query(None, description="Filter by source account ID"),
    status: Optional[str] = Query(None, description="Filter by status (COMPLETED, FLAGGED_BLOCKED)"),
    min_risk_score: Optional[float] = Query(None, ge=0, le=1, description="Filter by minimum risk score"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> List[TransactionRead]:
    txs = transaction_service.list_transactions(
        db,
        account_id=account_id,
        status=status,
        min_risk_score=min_risk_score,
        skip=skip,
        limit=limit,
    )
    return [TransactionRead.model_validate(t) for t in txs]


@router.get(
    "/{tx_id}",
    response_model=TransactionRead,
    summary="Get transaction details by ID",
)
def get_transaction(
    tx_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> TransactionRead:
    tx = transaction_service.get_transaction_or_404(db, tx_id)
    return TransactionRead.model_validate(tx)
