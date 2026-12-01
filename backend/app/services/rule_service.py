import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.rule import FraudRule
from app.models.user import User
from app.repositories.rule_repo import rule_repo
from app.schemas.rule import FraudRuleCreate, FraudRuleUpdate


def list_rules(db: Session, skip: int = 0, limit: int = 50) -> List[FraudRule]:
    return rule_repo.get_all(db, skip=skip, limit=limit)


def get_rule_or_404(db: Session, rule_id: uuid.UUID) -> FraudRule:
    rule = rule_repo.get_by_id(db, str(rule_id))
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Fraud rule not found"
        )
    return rule


def create_rule(db: Session, payload: FraudRuleCreate, creator: User) -> FraudRule:
    existing = rule_repo.get_by_code(db, payload.rule_code)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Rule with code '{payload.rule_code}' already exists",
        )
    rule = FraudRule(
        id=uuid.uuid4(),
        rule_code=payload.rule_code,
        name=payload.name,
        description=payload.description,
        severity=payload.severity,
        condition_logic=payload.condition_logic,
        is_active=payload.is_active,
        created_by=creator.id,
    )
    return rule_repo.create(db, rule)


def update_rule(
    db: Session, rule_id: uuid.UUID, payload: FraudRuleUpdate
) -> FraudRule:
    rule = get_rule_or_404(db, rule_id)
    updates = payload.model_dump(exclude_none=True)
    return rule_repo.update(db, rule, updates)
