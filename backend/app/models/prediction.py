import uuid
from sqlalchemy import Column, String, Boolean, Numeric, DateTime, ForeignKey, Index, UniqueConstraint, func
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import GUID, JSON_TYPE


class ModelPrediction(Base):
    """
    Stores predictive machine learning anomaly scores and feature snapshots
    for individual transactions.
    """
    __tablename__ = "model_predictions"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    transaction_id = Column(GUID, ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False, index=True)
    model_version = Column(String(50), nullable=False, index=True)
    anomaly_score = Column(Numeric(5, 4), nullable=False)  # Normalized 0.0000 - 1.0000
    is_anomaly = Column(Boolean, nullable=False, default=False)
    risk_category = Column(String(20), nullable=False, default="LOW")  # LOW, MEDIUM, HIGH, CRITICAL
    feature_snapshot = Column(JSON_TYPE(), nullable=False, default=dict)
    prediction_timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationship to transaction
    transaction = relationship("Transaction", back_populates="predictions")

    __table_args__ = (
        UniqueConstraint("transaction_id", "model_version", name="uq_tx_model_version"),
        Index("idx_predictions_score", "anomaly_score"),
        Index("idx_predictions_risk_category", "risk_category"),
        Index("idx_predictions_timestamp", "prediction_timestamp"),
    )
