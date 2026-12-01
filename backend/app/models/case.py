import uuid
from sqlalchemy import (
    Column,
    String,
    Boolean,
    Numeric,
    Text,
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    UniqueConstraint,
    func,
    Enum as SAEnum,
)
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import GUID, TimestampMixin
from app.models.enums import CasePriority, CaseStatus


class Case(Base, TimestampMixin):
    __tablename__ = "cases"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    case_number = Column(String(50), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    priority = Column(
        SAEnum(CasePriority, name="case_priority", native_enum=True),
        nullable=False,
        default=CasePriority.MEDIUM,
    )
    status = Column(
        SAEnum(CaseStatus, name="case_status", native_enum=True),
        nullable=False,
        default=CaseStatus.NEW,
    )
    assigned_to_user_id = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_by_user_id = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    total_fraud_amount = Column(Numeric(15, 2), nullable=False, default=0.00)
    closed_reason = Column(Text, nullable=True)
    closed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    assigned_to = relationship("User", back_populates="assigned_cases", foreign_keys=[assigned_to_user_id])
    created_by = relationship("User", back_populates="created_cases", foreign_keys=[created_by_user_id])
    alerts = relationship("FraudAlert", back_populates="case")
    case_transactions = relationship("CaseTransaction", back_populates="case", cascade="all, delete-orphan")
    notes = relationship("CaseNote", back_populates="case", cascade="all, delete-orphan")
    evidence = relationship("CaseEvidence", back_populates="case", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_cases_number", "case_number"),
        Index("idx_cases_status", "status"),
        Index("idx_cases_priority", "priority"),
        Index("idx_cases_assigned_user", "assigned_to_user_id"),
        Index("idx_cases_created_at", "created_at"),
    )


class CaseTransaction(Base):
    __tablename__ = "case_transactions"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    case_id = Column(GUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False)
    transaction_id = Column(GUID, ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False)
    added_by = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    notes = Column(Text, nullable=True)
    added_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    case = relationship("Case", back_populates="case_transactions")
    transaction = relationship("Transaction", back_populates="case_links")
    user = relationship("User")

    __table_args__ = (
        UniqueConstraint("case_id", "transaction_id", name="uq_case_transaction"),
        Index("idx_case_transactions_case", "case_id"),
        Index("idx_case_transactions_tx", "transaction_id"),
    )


class CaseNote(Base, TimestampMixin):
    __tablename__ = "case_notes"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    case_id = Column(GUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False)
    author_id = Column(GUID, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    content = Column(Text, nullable=False)
    is_internal = Column(Boolean, nullable=False, default=True)

    # Relationships
    case = relationship("Case", back_populates="notes")
    author = relationship("User", back_populates="case_notes")

    __table_args__ = (
        Index("idx_case_notes_case", "case_id"),
        Index("idx_case_notes_author", "author_id"),
    )


class CaseEvidence(Base):
    __tablename__ = "case_evidence"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    case_id = Column(GUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False)
    uploaded_by = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    file_name = Column(String(255), nullable=False)
    file_url = Column(String(1000), nullable=False)
    file_hash = Column(String(64), nullable=False)
    file_size_bytes = Column(BigInteger, nullable=False)
    evidence_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    case = relationship("Case", back_populates="evidence")
    uploader = relationship("User", back_populates="case_evidence")

    __table_args__ = (
        Index("idx_case_evidence_case", "case_id"),
        Index("idx_case_evidence_hash", "file_hash"),
    )
