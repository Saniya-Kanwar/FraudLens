import os
import json
import uuid
from pathlib import Path
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from ml.features.feature_extractor import FeatureExtractor
from ml.models.isolation_forest_model import FraudIsolationForest
from ml.pipelines.trainer import train_and_evaluate_model, get_default_model_dir
from app.repositories.transaction_repo import transaction_repo
from app.repositories.prediction_repo import prediction_repo
from app.models.prediction import ModelPrediction


class MLAnomalyService:
    """
    Core Machine Learning Anomaly Detection Service for FraudLens.
    Coordinates feature extraction from PostgreSQL, Isolation Forest scoring,
    risk category classification, and persistent storage of predictions.
    """

    def __init__(self, model_version: str = "v1.0.0"):
        self.model_version = model_version
        self.model_dir = get_default_model_dir()
        self.model: Optional[FraudIsolationForest] = None
        self._ensure_model_loaded()

    def _ensure_model_loaded(self) -> FraudIsolationForest:
        """
        Loads the latest trained model artifact from disk, or trains a baseline model
        if no artifact exists yet.
        """
        if self.model is not None and self.model.is_fitted:
            return self.model

        latest_path = self.model_dir / "anomaly_detector_latest.joblib"
        version_path = self.model_dir / f"anomaly_detector_{self.model_version.replace('.', '_')}.joblib"

        for p in [latest_path, version_path]:
            if p.exists():
                try:
                    self.model = FraudIsolationForest.load(str(p))
                    return self.model
                except Exception:
                    pass

        # If not found or loading failed, train a default model
        summary = train_and_evaluate_model(
            n_samples=5000,
            anomaly_ratio=0.08,
            model_version=self.model_version,
            save_artifact=True,
            output_dir=str(self.model_dir),
        )
        self.model = FraudIsolationForest.load(summary["artifact_path"])
        return self.model

    def predict_transaction(
        self,
        db: Session,
        transaction_id: uuid.UUID,
        persist: bool = True,
    ) -> Dict[str, Any]:
        """
        Extracts features and generates an anomaly prediction for a single transaction.
        Optionally persists the prediction to the database.
        """
        model = self._ensure_model_loaded()
        tx = transaction_repo.get_by_id(db, transaction_id)
        if not tx:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Transaction with ID '{transaction_id}' was not found.",
            )

        features = FeatureExtractor.extract_from_db(db, tx)
        pred_dict = model.predict_features(features)
        pred_dict["transaction_id"] = str(transaction_id)

        if persist:
            record = prediction_repo.record_prediction(
                db=db,
                transaction_id=transaction_id,
                model_version=pred_dict["model_version"],
                anomaly_score=pred_dict["anomaly_score"],
                is_anomaly=pred_dict["is_anomaly"],
                risk_category=pred_dict["risk_category"],
                feature_snapshot=pred_dict["feature_snapshot"],
            )
            pred_dict["prediction_id"] = str(record.id)
            pred_dict["prediction_timestamp"] = (
                record.prediction_timestamp.isoformat()
                if record.prediction_timestamp
                else None
            )

        return pred_dict

    def batch_predict(
        self,
        db: Session,
        transaction_ids: List[uuid.UUID],
        persist: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Generates predictions for a batch of transaction IDs.
        """
        results = []
        for tx_id in transaction_ids:
            try:
                res = self.predict_transaction(db, tx_id, persist=persist)
                results.append(res)
            except HTTPException as e:
                results.append({
                    "transaction_id": str(tx_id),
                    "error": e.detail,
                    "anomaly_score": None,
                    "is_anomaly": None,
                    "risk_category": "UNKNOWN",
                })
        return results

    def get_transaction_prediction(
        self, db: Session, transaction_id: uuid.UUID
    ) -> Optional[ModelPrediction]:
        """Retrieves stored prediction for a given transaction."""
        return prediction_repo.get_latest_for_transaction(db, transaction_id)

    def get_model_info(self) -> Dict[str, Any]:
        """Retrieves active model metadata and evaluation summary."""
        model = self._ensure_model_loaded()
        meta = model.get_metadata()

        eval_summary = None
        latest_meta_path = self.model_dir / "anomaly_detector_latest_meta.json"
        if latest_meta_path.exists():
            try:
                with open(latest_meta_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    eval_summary = data.get("evaluation")
            except Exception:
                pass

        return {
            "active_model": meta,
            "latest_evaluation": eval_summary,
            "complementary_architecture_note": (
                "FraudLens uses Isolation Forest unsupervised anomaly detection to score statistical divergence, "
                "operating alongside deterministic SQL rule engines. High anomaly scores flag unusual behavior "
                "for analyst review and case escalation, but do not replace rule-based determinations."
            ),
        }

    def train_model(
        self,
        n_samples: int = 5000,
        anomaly_ratio: float = 0.08,
        anomaly_threshold: float = 0.70,
        n_estimators: int = 150,
        contamination: float = 0.08,
        new_version: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Triggers training of a new Isolation Forest model artifact and hot-reloads the active service.
        """
        version = new_version or f"v{int(self.model_version.replace('v', '').split('.')[0]) + 1}.0.0"
        summary = train_and_evaluate_model(
            n_samples=n_samples,
            anomaly_ratio=anomaly_ratio,
            model_version=version,
            anomaly_threshold=anomaly_threshold,
            n_estimators=n_estimators,
            contamination=contamination,
            save_artifact=True,
            output_dir=str(self.model_dir),
        )
        self.model_version = version
        self.model = FraudIsolationForest.load(summary["artifact_path"])
        return summary

    def get_statistics(self, db: Session) -> Dict[str, Any]:
        """Returns statistics on scored transactions, anomaly rates, and risk categories."""
        return prediction_repo.get_statistics(db)


ml_service = MLAnomalyService()
