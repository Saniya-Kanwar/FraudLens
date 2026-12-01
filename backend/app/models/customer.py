import uuid
from sqlalchemy import Column, String, Boolean, Numeric, DateTime, ForeignKey, Index, func, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import GUID, TimestampMixin, JSON_TYPE
from app.models.enums import KYCStatus, AccountType, AccountStatus, RiskLevel


class Customer(Base, TimestampMixin):
    __tablename__ = "customers"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    external_customer_id = Column(String(100), unique=True, nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    kyc_status = Column(
        SAEnum(KYCStatus, name="kyc_status", native_enum=True),
        nullable=False,
        default=KYCStatus.PENDING,
    )
    baseline_risk_score = Column(Numeric(5, 4), default=0.0000, nullable=False)
    customer_metadata = Column("metadata", JSON_TYPE(), nullable=False, default=dict)

    # Relationships
    accounts = relationship("Account", back_populates="customer", cascade="all, delete-orphan")
    devices = relationship("Device", back_populates="customer")

    __table_args__ = (
        Index("idx_customers_external_id", "external_customer_id"),
        Index("idx_customers_kyc_status", "kyc_status"),
        Index("idx_customers_risk_score", "baseline_risk_score"),
    )


class Account(Base, TimestampMixin):
    __tablename__ = "accounts"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    customer_id = Column(GUID, ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False)
    account_number = Column(String(64), unique=True, nullable=False, index=True)
    account_type = Column(
        SAEnum(AccountType, name="account_type", native_enum=True),
        nullable=False,
        default=AccountType.CHECKING,
    )
    currency = Column(String(3), nullable=False, default="USD")
    balance = Column(Numeric(15, 2), nullable=False, default=0.00)
    status = Column(
        SAEnum(AccountStatus, name="account_status", native_enum=True),
        nullable=False,
        default=AccountStatus.ACTIVE,
    )
    opened_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    customer = relationship("Customer", back_populates="accounts")
    outgoing_transactions = relationship(
        "Transaction",
        back_populates="source_account",
        foreign_keys="[Transaction.source_account_id]",
    )
    incoming_transactions = relationship(
        "Transaction",
        back_populates="destination_account",
        foreign_keys="[Transaction.destination_account_id]",
    )

    __table_args__ = (
        Index("idx_accounts_customer_id", "customer_id"),
        Index("idx_accounts_status", "status"),
        Index("idx_accounts_account_number", "account_number"),
    )


class Device(Base):
    __tablename__ = "devices"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    customer_id = Column(GUID, ForeignKey("customers.id", ondelete="SET NULL"), nullable=True)
    device_fingerprint = Column(String(255), unique=True, nullable=False, index=True)
    device_type = Column(String(50), nullable=True)
    os = Column(String(50), nullable=True)
    browser = Column(String(50), nullable=True)
    ip_address = Column(String(45), nullable=True)
    is_trusted = Column(Boolean, nullable=False, default=False)
    first_seen_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_seen_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    customer = relationship("Customer", back_populates="devices")
    transactions = relationship("Transaction", back_populates="device")

    __table_args__ = (
        Index("idx_devices_customer_id", "customer_id"),
        Index("idx_devices_fingerprint", "device_fingerprint"),
        Index("idx_devices_ip_address", "ip_address"),
    )


class Merchant(Base):
    __tablename__ = "merchants"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    merchant_name = Column(String(200), nullable=False)
    merchant_category_code = Column(String(10), nullable=False, index=True)
    country_code = Column(String(3), nullable=False, default="USA")
    risk_level = Column(
        SAEnum(RiskLevel, name="risk_level", native_enum=True),
        nullable=False,
        default=RiskLevel.LOW,
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    transactions = relationship("Transaction", back_populates="merchant")

    __table_args__ = (
        Index("idx_merchants_mcc", "merchant_category_code"),
        Index("idx_merchants_risk_level", "risk_level"),
    )
