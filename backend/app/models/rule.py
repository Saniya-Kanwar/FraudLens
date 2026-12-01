import uuid
from sqlalchemy import Column, String, Boolean, Numeric, Text, DateTime, ForeignKey, Index, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import GUID, TimestampMixin, JSON_TYPE
from app.models.enums import RuleSeverity, AlertStatus


class FraudRule(Base, TimestampMixin):
    __tablename__ = "fraud_rules"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    rule_code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    severity = Column(
        SAEnum(RuleSeverity, name="rule_severity", native_enum=True),
        nullable=False,
        default=RuleSeverity.MEDIUM,
    )
    condition_logic = Column(JSON_TYPE(), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_by = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    # Relationships
    creator = relationship("User", back_populates="authored_rules")
    alerts = relationship("FraudAlert", back_populates="rule")

    __table_args__ = (
        Index("idx_fraud_rules_active", "is_active"),
        Index("idx_fraud_rules_code", "rule_code"),
    )


class FraudAlert(Base):
    __tablename__ = "fraud_alerts"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    transaction_id = Column(GUID, ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False)
    rule_id = Column(GUID, ForeignKey("fraud_rules.id", ondelete="SET NULL"), nullable=True)
    case_id = Column(GUID, ForeignKey("cases.id", ondelete="SET NULL"), nullable=True)
    alert_title = Column(String(255), nullable=False)
    severity = Column(
        SAEnum(RuleSeverity, name="rule_severity", native_enum=True),
        nullable=False,
        default=RuleSeverity.MEDIUM,
    )
    risk_score = Column(Numeric(5, 4), default=0.0000, nullable=False)
    status = Column(
        SAEnum(AlertStatus, name="alert_status", native_enum=True),
        nullable=False,
        default=AlertStatus.NEW,
    )
    context_data = Column(JSON_TYPE(), nullable=False, default=dict)
    created_at = Column(TimestampMixin.created_at.type, server_default=TimestampMixin.created_at.server_default, nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    transaction = relationship("Transaction", back_populates="alerts")
    rule = relationship("FraudRule", back_populates="alerts")
    case = relationship("Case", back_populates="alerts")

    __table_args__ = (
        Index("idx_fraud_alerts_tx", "transaction_id"),
        Index("idx_fraud_alerts_rule", "rule_id"),
        Index("idx_fraud_alerts_case", "case_id"),
        Index("idx_fraud_alerts_status", "status"),
        Index("idx_fraud_alerts_severity", "severity"),
        Index("idx_fraud_alerts_created_at", "created_at"),
    )
