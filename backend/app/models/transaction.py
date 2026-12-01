import uuid
from sqlalchemy import Column, String, Numeric, DateTime, ForeignKey, Index, func, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import GUID, JSON_TYPE
from app.models.enums import TransactionType, TransactionChannel, TransactionStatus, RuleSeverity


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    external_tx_id = Column(String(100), unique=True, nullable=False, index=True)
    source_account_id = Column(GUID, ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=True)
    destination_account_id = Column(GUID, ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=True)
    merchant_id = Column(GUID, ForeignKey("merchants.id", ondelete="SET NULL"), nullable=True)
    device_id = Column(GUID, ForeignKey("devices.id", ondelete="SET NULL"), nullable=True)
    amount = Column(Numeric(15, 2), nullable=False)
    currency = Column(String(3), nullable=False, default="USD")
    tx_type = Column(
        SAEnum(TransactionType, name="transaction_type", native_enum=True),
        nullable=False,
    )
    channel = Column(
        SAEnum(TransactionChannel, name="transaction_channel", native_enum=True),
        nullable=False,
    )
    status = Column(
        SAEnum(TransactionStatus, name="transaction_status", native_enum=True),
        nullable=False,
        default=TransactionStatus.COMPLETED,
    )
    ml_risk_score = Column(Numeric(5, 4), default=0.0000, nullable=False)
    latitude = Column(Numeric(9, 6), nullable=True)
    longitude = Column(Numeric(9, 6), nullable=True)
    raw_payload = Column(JSON_TYPE(), nullable=False, default=dict)
    tx_timestamp = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    source_account = relationship(
        "Account",
        back_populates="outgoing_transactions",
        foreign_keys=[source_account_id],
    )
    destination_account = relationship(
        "Account",
        back_populates="incoming_transactions",
        foreign_keys=[destination_account_id],
    )
    merchant = relationship("Merchant", back_populates="transactions")
    device = relationship("Device", back_populates="transactions")
    alerts = relationship("FraudAlert", back_populates="transaction", cascade="all, delete-orphan")
    case_links = relationship("CaseTransaction", back_populates="transaction", cascade="all, delete-orphan")
    graph_edges = relationship("TransactionGraphEdge", back_populates="transaction")
    predictions = relationship("ModelPrediction", back_populates="transaction", cascade="all, delete-orphan")

    @property
    def risk_level(self) -> str:
        """
        Computes the effective risk level combining deterministic rule alerts and ML anomaly score.
        """
        score = float(self.ml_risk_score) if self.ml_risk_score is not None else 0.0
        has_critical = self.status == TransactionStatus.FLAGGED_BLOCKED
        if hasattr(self, "alerts") and self.alerts:
            for a in self.alerts:
                if a.severity == RuleSeverity.CRITICAL:
                    has_critical = True
                elif a.risk_score and float(a.risk_score) > score:
                    score = float(a.risk_score)
        if score >= 0.85 or has_critical:
            return "CRITICAL"
        elif score >= 0.70:
            return "HIGH"
        elif score >= 0.45:
            return "MEDIUM"
        return "LOW"

    __table_args__ = (
        Index("idx_transactions_source", "source_account_id", "tx_timestamp"),
        Index("idx_transactions_dest", "destination_account_id", "tx_timestamp"),
        Index("idx_transactions_merchant", "merchant_id"),
        Index("idx_transactions_device", "device_id"),
        Index("idx_transactions_ml_risk_score", "ml_risk_score"),
        Index("idx_transactions_status", "status"),
        Index("idx_transactions_timestamp", "tx_timestamp"),
    )


class TransactionGraphEdge(Base):
    __tablename__ = "transaction_graph_edges"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    source_entity_type = Column(String(50), nullable=False)
    source_entity_id = Column(GUID, nullable=False)
    target_entity_type = Column(String(50), nullable=False)
    target_entity_id = Column(GUID, nullable=False)
    edge_type = Column(String(50), nullable=False)
    weight = Column(Numeric(15, 2), nullable=False, default=1.00)
    transaction_id = Column(GUID, ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    transaction = relationship("Transaction", back_populates="graph_edges")

    __table_args__ = (
        Index("idx_graph_edges_source", "source_entity_type", "source_entity_id"),
        Index("idx_graph_edges_target", "target_entity_type", "target_entity_id"),
        Index("idx_graph_edges_type", "edge_type"),
        Index("idx_graph_edges_tx", "transaction_id"),
    )
