"""
Repositories for FraudRule and FraudAlert.
"""
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.rule import FraudRule, FraudAlert
from app.models.enums import AlertStatus, RuleSeverity
from app.repositories.base import BaseRepository


class FraudRuleRepository(BaseRepository[FraudRule]):
    def __init__(self):
        super().__init__(FraudRule)

    def get_active_rules(self, db: Session) -> List[FraudRule]:
        """Returns all active fraud detection rules, ordered by severity (critical first)."""
        severity_order = {
            "CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3,
        }
        stmt = select(FraudRule).where(FraudRule.is_active == True)
        rules = list(db.scalars(stmt).all())
        return sorted(rules, key=lambda r: severity_order.get(r.severity.value, 99))

    def get_by_code(self, db: Session, rule_code: str) -> Optional[FraudRule]:
        stmt = select(FraudRule).where(FraudRule.rule_code == rule_code)
        return db.scalars(stmt).first()


class FraudAlertRepository(BaseRepository[FraudAlert]):
    def __init__(self):
        super().__init__(FraudAlert)

    def get_by_transaction(self, db: Session, transaction_id: str) -> List[FraudAlert]:
        stmt = (
            select(FraudAlert)
            .where(FraudAlert.transaction_id == transaction_id)
            .order_by(FraudAlert.created_at.desc())
        )
        return list(db.scalars(stmt).all())

    def create_alert(
        self,
        db: Session,
        transaction_id: uuid.UUID,
        alert_title: str,
        severity: RuleSeverity,
        risk_score: float,
        context_data: dict,
        rule_id: Optional[uuid.UUID] = None,
    ) -> FraudAlert:
        # Deduplication guard: prevent identical alerts for the same transaction
        stmt = select(FraudAlert).where(FraudAlert.transaction_id == transaction_id)
        if rule_id is not None:
            stmt = stmt.where(FraudAlert.rule_id == rule_id)
        else:
            stmt = stmt.where(FraudAlert.alert_title == alert_title)

        existing = db.scalars(stmt).first()
        if existing:
            return existing

        alert = FraudAlert(
            transaction_id=transaction_id,
            rule_id=rule_id,
            alert_title=alert_title,
            severity=severity,
            risk_score=risk_score,
            status=AlertStatus.NEW,
            context_data=context_data,
        )
        db.add(alert)
        db.flush()
        return alert

    def list_filtered(
        self,
        db: Session,
        status: Optional[str] = None,
        severity: Optional[str] = None,
        transaction_id: Optional[uuid.UUID] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[FraudAlert]:
        stmt = select(FraudAlert)
        if status:
            stmt = stmt.where(FraudAlert.status == status)
        if severity:
            stmt = stmt.where(FraudAlert.severity == severity)
        if transaction_id is not None:
            stmt = stmt.where(FraudAlert.transaction_id == transaction_id)
        stmt = stmt.order_by(FraudAlert.created_at.desc()).offset(skip).limit(limit)
        return list(db.scalars(stmt).all())

    def triage(
        self,
        db: Session,
        alert: FraudAlert,
        new_status: AlertStatus,
    ) -> FraudAlert:
        alert.status = new_status
        if new_status in (AlertStatus.DISMISSED_FALSE_POSITIVE, AlertStatus.RESOLVED):
            alert.resolved_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(alert)
        return alert


rule_repo = FraudRuleRepository()
alert_repo = FraudAlertRepository()
