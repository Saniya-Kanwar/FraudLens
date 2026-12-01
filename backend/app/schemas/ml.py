import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class PredictionResponse(BaseModel):
    transaction_id: uuid.UUID
    model_version: str
    anomaly_score: float
    is_anomaly: bool
    risk_category: str
    feature_snapshot: Optional[Dict[str, Any]] = None
    prediction_timestamp: Optional[datetime] = None
    explanation: Optional[str] = None

    model_config = {"from_attributes": True}


class BatchPredictionRequest(BaseModel):
    transaction_ids: List[uuid.UUID] = Field(..., min_length=1, max_length=100)
    persist: bool = True


class BatchPredictionItem(BaseModel):
    transaction_id: uuid.UUID
    model_version: Optional[str] = None
    anomaly_score: Optional[float] = None
    is_anomaly: Optional[bool] = None
    risk_category: str
    error: Optional[str] = None


class BatchPredictionResponse(BaseModel):
    predictions: List[BatchPredictionItem]
    total_requested: int
    total_successful: int


class ModelInfoResponse(BaseModel):
    active_model: Dict[str, Any]
    latest_evaluation: Optional[Dict[str, Any]] = None
    complementary_architecture_note: str


class ModelTrainRequest(BaseModel):
    n_samples: int = Field(5000, ge=1000, le=50000)
    anomaly_ratio: float = Field(0.08, ge=0.01, le=0.30)
    anomaly_threshold: float = Field(0.70, ge=0.50, le=0.95)
    new_version: Optional[str] = None


class ModelTrainResponse(BaseModel):
    model_version: str
    artifact_path: str
    training_samples: int
    test_samples: int
    evaluation: Dict[str, Any]


class SuspiciousStatsResponse(BaseModel):
    total_scored_transactions: int
    total_anomalies_detected: int
    anomaly_rate_percent: float
    average_anomaly_score: float
    by_risk_category: Dict[str, int]
    top_anomalous_transaction_ids: List[Dict[str, Any]]
