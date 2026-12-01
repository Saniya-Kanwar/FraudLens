import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel

from app.models.enums import RuleSeverity, AlertStatus


class FraudAlertRead(BaseModel):
    id: uuid.UUID
    transaction_id: uuid.UUID
    rule_id: Optional[uuid.UUID] = None
    case_id: Optional[uuid.UUID] = None
    alert_title: str
    severity: RuleSeverity
    risk_score: float
    status: AlertStatus
    context_data: Dict[str, Any]
    created_at: datetime
    resolved_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class FraudAlertTriageRequest(BaseModel):
    status: AlertStatus
