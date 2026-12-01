import uuid
from sqlalchemy import Column, String, Boolean, ForeignKey, Index, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import GUID, TimestampMixin, JSON_TYPE
from app.models.enums import UserRole


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(150), nullable=False)
    role = Column(
        SAEnum(UserRole, name="user_role", native_enum=True),
        nullable=False,
        default=UserRole.ANALYST,
    )
    is_active = Column(Boolean, nullable=False, default=True)

    # Relationships
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")
    assigned_cases = relationship("Case", back_populates="assigned_to", foreign_keys="[Case.assigned_to_user_id]")
    created_cases = relationship("Case", back_populates="created_by", foreign_keys="[Case.created_by_user_id]")
    case_notes = relationship("CaseNote", back_populates="author")
    case_evidence = relationship("CaseEvidence", back_populates="uploader")
    authored_rules = relationship("FraudRule", back_populates="creator")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(100), nullable=False)
    resource_type = Column(String(100), nullable=False)
    resource_id = Column(String(100), nullable=True)
    details = Column(JSON_TYPE(), nullable=False, default=dict)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(TimestampMixin.created_at.type, server_default=TimestampMixin.created_at.server_default, nullable=False)

    # Relationship
    user = relationship("User", back_populates="audit_logs")

    __table_args__ = (
        Index("idx_audit_logs_user_id", "user_id"),
        Index("idx_audit_logs_action", "action"),
        Index("idx_audit_logs_resource", "resource_type", "resource_id"),
        Index("idx_audit_logs_created_at", "created_at"),
    )
