import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

from app.models.enums import RuleSeverity


class FraudRuleBase(BaseModel):
    rule_code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = None
    severity: RuleSeverity = RuleSeverity.MEDIUM
    condition_logic: Dict[str, Any] = Field(..., description="JSON-defined rule condition logic")
    is_active: bool = True


class FraudRuleCreate(FraudRuleBase):
    pass


class FraudRuleUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=150)
    description: Optional[str] = None
    severity: Optional[RuleSeverity] = None
    condition_logic: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class FraudRuleRead(FraudRuleBase):
    id: uuid.UUID
    created_by: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
