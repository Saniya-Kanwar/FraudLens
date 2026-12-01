import uuid
from decimal import Decimal
from typing import Optional, List, Dict, Any
from sqlalchemy import select, func, desc
from sqlalchemy.orm import Session

from app.models.prediction import ModelPrediction
from app.repositories.base import BaseRepository


class PredictionRepository(BaseRepository[ModelPrediction]):
    def __init__(self):
        super().__init__(ModelPrediction)

    def get_by_transaction_and_version(
        self, db: Session, transaction_id: uuid.UUID, model_version: str
    ) -> Optional[ModelPrediction]:
        stmt = select(ModelPrediction).where(
            ModelPrediction.transaction_id == transaction_id,
            ModelPrediction.model_version == model_version,
        )
        return db.scalars(stmt).first()

    def get_latest_for_transaction(
        self, db: Session, transaction_id: uuid.UUID
    ) -> Optional[ModelPrediction]:
        stmt = (
            select(ModelPrediction)
            .where(ModelPrediction.transaction_id == transaction_id)
            .order_by(ModelPrediction.prediction_timestamp.desc())
        )
        return db.scalars(stmt).first()

    def record_prediction(
        self,
        db: Session,
        transaction_id: uuid.UUID,
        model_version: str,
        anomaly_score: float,
        is_anomaly: bool,
        risk_category: str,
        feature_snapshot: Dict[str, Any],
    ) -> ModelPrediction:
        """
        Stores prediction. If a prediction for (transaction_id, model_version) already exists,
        updates it (idempotent prediction recording).
        """
        score_dec = Decimal(f"{anomaly_score:.4f}")
        existing = self.get_by_transaction_and_version(db, transaction_id, model_version)
        if existing:
            existing.anomaly_score = score_dec
            existing.is_anomaly = is_anomaly
            existing.risk_category = risk_category
            existing.feature_snapshot = feature_snapshot
            db.flush()
            return existing

        pred = ModelPrediction(
            id=uuid.uuid4(),
            transaction_id=transaction_id,
            model_version=model_version,
            anomaly_score=score_dec,
            is_anomaly=is_anomaly,
            risk_category=risk_category,
            feature_snapshot=feature_snapshot,
        )
        db.add(pred)
        db.flush()
        return pred

    def list_filtered(
        self,
        db: Session,
        risk_category: Optional[str] = None,
        is_anomaly: Optional[bool] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[ModelPrediction]:
        stmt = select(ModelPrediction)
        if risk_category:
            stmt = stmt.where(ModelPrediction.risk_category == risk_category.upper().strip())
        if is_anomaly is not None:
            stmt = stmt.where(ModelPrediction.is_anomaly == is_anomaly)
        stmt = stmt.order_by(ModelPrediction.prediction_timestamp.desc()).offset(skip).limit(limit)
        return list(db.scalars(stmt).all())

    def get_statistics(self, db: Session) -> Dict[str, Any]:
        """
        Aggregates model prediction metrics and distribution across transactions.
        """
        total = db.scalar(select(func.count()).select_from(ModelPrediction)) or 0
        anomalies = (
            db.scalar(
                select(func.count())
                .select_from(ModelPrediction)
                .where(ModelPrediction.is_anomaly == True)
            )
            or 0
        )
        avg_score = (
            db.scalar(select(func.avg(ModelPrediction.anomaly_score)).select_from(ModelPrediction))
            or 0.0
        )

        # Risk categories counts
        cat_stmt = select(
            ModelPrediction.risk_category, func.count(ModelPrediction.id)
        ).group_by(ModelPrediction.risk_category)
        cat_counts = {r[0]: r[1] for r in db.execute(cat_stmt).all()}

        # Top 5 most anomalous recent predictions
        top_stmt = (
            select(ModelPrediction)
            .order_by(ModelPrediction.anomaly_score.desc())
            .limit(5)
        )
        top_preds = list(db.scalars(top_stmt).all())

        return {
            "total_scored_transactions": total,
            "total_anomalies_detected": anomalies,
            "anomaly_rate_percent": round((anomalies / total * 100), 2) if total > 0 else 0.0,
            "average_anomaly_score": round(float(avg_score), 4),
            "by_risk_category": {
                "LOW": cat_counts.get("LOW", 0),
                "MEDIUM": cat_counts.get("MEDIUM", 0),
                "HIGH": cat_counts.get("HIGH", 0),
                "CRITICAL": cat_counts.get("CRITICAL", 0),
            },
            "top_anomalous_transaction_ids": [
                {"transaction_id": str(p.transaction_id), "anomaly_score": float(p.anomaly_score), "risk_category": p.risk_category}
                for p in top_preds
            ],
        }


prediction_repo = PredictionRepository()
