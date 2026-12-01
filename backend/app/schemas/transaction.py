import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

from app.models.enums import TransactionType, TransactionChannel, TransactionStatus, RuleSeverity, AlertStatus


class TransactionBase(BaseModel):
    external_tx_id: str = Field(..., min_length=1, max_length=100)
    source_account_id: Optional[uuid.UUID] = None
    destination_account_id: Optional[uuid.UUID] = None
    merchant_id: Optional[uuid.UUID] = None
    device_id: Optional[uuid.UUID] = None
    amount: Decimal = Field(..., gt=0, decimal_places=2)
    currency: str = Field("USD", min_length=3, max_length=3)
    tx_type: TransactionType
    channel: TransactionChannel
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    raw_payload: Optional[Dict[str, Any]] = None
    tx_timestamp: Optional[datetime] = None


class TransactionCreate(TransactionBase):
    ml_risk_score: Optional[Decimal] = Field(default=Decimal("0.0000"), ge=0, le=1)


class TransactionRead(TransactionBase):
    id: uuid.UUID
    status: TransactionStatus
    ml_risk_score: Decimal
    risk_level: Optional[str] = "LOW"
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertSummary(BaseModel):
    id: uuid.UUID
    rule_id: Optional[uuid.UUID] = None
    alert_title: str
    severity: RuleSeverity
    risk_score: float
    status: AlertStatus
    context_data: Dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class TransactionIngestResponse(BaseModel):
    transaction: TransactionRead
    alerts: List[AlertSummary]
    fraud_detected: bool
    ml_prediction: Optional[Dict[str, Any]] = None
    aggregate_risk_score: Optional[float] = None
    risk_level: Optional[str] = None
