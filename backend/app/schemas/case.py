import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field

from app.models.enums import CasePriority, CaseStatus
from app.schemas.transaction import TransactionRead
from app.schemas.alert import FraudAlertRead


class CaseBase(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = None
    priority: CasePriority = CasePriority.MEDIUM


class CaseCreate(CaseBase):
    assigned_to_user_id: Optional[uuid.UUID] = None
    alert_ids: Optional[List[uuid.UUID]] = Field(default=None, description="Optional list of alerts to associate")


class CaseUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=200)
    description: Optional[str] = None
    priority: Optional[CasePriority] = None
    status: Optional[CaseStatus] = None
    assigned_to_user_id: Optional[uuid.UUID] = None
    closed_reason: Optional[str] = None


class CaseRead(CaseBase):
    id: uuid.UUID
    case_number: str
    status: CaseStatus
    assigned_to_user_id: Optional[uuid.UUID] = None
    created_by_user_id: Optional[uuid.UUID] = None
    total_fraud_amount: Decimal
    closed_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    closed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class CaseNoteCreate(BaseModel):
    content: str = Field(..., min_length=1)
    is_internal: bool = True


class CaseNoteRead(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    author_id: uuid.UUID
    content: str
    is_internal: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CaseEvidenceCreate(BaseModel):
    file_name: str = Field(..., min_length=1, max_length=255)
    file_url: str = Field(..., min_length=1, max_length=1000)
    file_hash: str = Field(..., min_length=32, max_length=64, description="SHA-256 file checksum")
    file_size_bytes: int = Field(..., gt=0)
    evidence_type: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class CaseEvidenceRead(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    uploaded_by: Optional[uuid.UUID] = None
    file_name: str
    file_url: str
    file_hash: str
    file_size_bytes: int
    evidence_type: str
    description: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class CaseTransactionAdd(BaseModel):
    transaction_id: uuid.UUID
    notes: Optional[str] = None


class CaseTransactionRead(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    transaction_id: uuid.UUID
    added_by: Optional[uuid.UUID] = None
    notes: Optional[str] = None
    added_at: datetime
    transaction: Optional[TransactionRead] = None

    model_config = {"from_attributes": True}


class CaseDetailRead(CaseRead):
    notes: List[CaseNoteRead] = []
    evidence: List[CaseEvidenceRead] = []
    case_transactions: List[CaseTransactionRead] = []
    alerts: List[FraudAlertRead] = []

    model_config = {"from_attributes": True}
