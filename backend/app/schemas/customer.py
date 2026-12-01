import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

from app.models.enums import KYCStatus, AccountType, AccountStatus, RiskLevel


# Customer
class CustomerCreate(BaseModel):
    external_customer_id: str = Field(..., min_length=1, max_length=100)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: Optional[str] = None
    phone: Optional[str] = None
    kyc_status: KYCStatus = KYCStatus.PENDING
    baseline_risk_score: Decimal = Field(default=Decimal("0.0000"), ge=0, le=1)
    customer_metadata: Optional[Dict[str, Any]] = None


class CustomerRead(BaseModel):
    id: uuid.UUID
    external_customer_id: str
    first_name: str
    last_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    kyc_status: KYCStatus
    baseline_risk_score: Decimal
    customer_metadata: Dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


# Account
class AccountCreate(BaseModel):
    customer_id: uuid.UUID
    account_number: str = Field(..., min_length=1, max_length=64)
    account_type: AccountType = AccountType.CHECKING
    currency: str = Field("USD", min_length=3, max_length=3)
    balance: Decimal = Field(default=Decimal("0.00"), ge=0)
    status: AccountStatus = AccountStatus.ACTIVE


class AccountRead(BaseModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    account_number: str
    account_type: AccountType
    currency: str
    balance: Decimal
    status: AccountStatus
    opened_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


# Device
class DeviceCreate(BaseModel):
    customer_id: Optional[uuid.UUID] = None
    device_fingerprint: str = Field(..., min_length=1, max_length=255)
    device_type: Optional[str] = None
    os: Optional[str] = None
    browser: Optional[str] = None
    ip_address: Optional[str] = None
    is_trusted: bool = False


class DeviceRead(BaseModel):
    id: uuid.UUID
    customer_id: Optional[uuid.UUID] = None
    device_fingerprint: str
    device_type: Optional[str] = None
    os: Optional[str] = None
    browser: Optional[str] = None
    ip_address: Optional[str] = None
    is_trusted: bool
    first_seen_at: datetime
    last_seen_at: datetime

    model_config = {"from_attributes": True}


# Merchant
class MerchantCreate(BaseModel):
    merchant_name: str = Field(..., min_length=1, max_length=200)
    merchant_category_code: str = Field(..., min_length=1, max_length=10)
    country_code: str = Field("USA", min_length=2, max_length=3)
    risk_level: RiskLevel = RiskLevel.LOW


class MerchantRead(BaseModel):
    id: uuid.UUID
    merchant_name: str
    merchant_category_code: str
    country_code: str
    risk_level: RiskLevel
    created_at: datetime

    model_config = {"from_attributes": True}
