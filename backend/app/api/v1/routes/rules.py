import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_active_user, require_senior_or_admin, require_analyst_or_above
from app.models.user import User
from app.schemas.rule import FraudRuleCreate, FraudRuleUpdate, FraudRuleRead
from app.services import rule_service

router = APIRouter(prefix="/rules", tags=["Fraud Rules"])


@router.get(
    "/",
    response_model=List[FraudRuleRead],
    summary="List all fraud detection rules",
)
def list_rules(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> List[FraudRuleRead]:
    rules = rule_service.list_rules(db, skip=skip, limit=limit)
    return [FraudRuleRead.model_validate(r) for r in rules]


@router.post(
    "/",
    response_model=FraudRuleRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new fraud rule (SENIOR_INVESTIGATOR or ADMIN)",
)
def create_rule(
    payload: FraudRuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_senior_or_admin),
) -> FraudRuleRead:
    rule = rule_service.create_rule(db, payload, current_user)
    return FraudRuleRead.model_validate(rule)


@router.get(
    "/{rule_id}",
    response_model=FraudRuleRead,
    summary="Get fraud rule details by ID",
)
def get_rule(
    rule_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> FraudRuleRead:
    rule = rule_service.get_rule_or_404(db, rule_id)
    return FraudRuleRead.model_validate(rule)


@router.patch(
    "/{rule_id}",
    response_model=FraudRuleRead,
    summary="Update or toggle a fraud rule (SENIOR_INVESTIGATOR or ADMIN)",
)
def update_rule(
    rule_id: uuid.UUID,
    payload: FraudRuleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_senior_or_admin),
) -> FraudRuleRead:
    rule = rule_service.update_rule(db, rule_id, payload)
    return FraudRuleRead.model_validate(rule)
