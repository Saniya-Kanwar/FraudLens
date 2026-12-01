import os
import joblib
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Union
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from ml.features.feature_extractor import FEATURE_NAMES, FeatureExtractor


class FraudIsolationForest:
    """
    Production Isolation Forest wrapper for detecting anomalous transactions.
    Produces calibrated, normalized anomaly scores in the range [0.00, 1.00],
    where 0.00 denotes completely typical activity and 1.00 denotes extreme anomaly.
    """

    def __init__(
        self,
        n_estimators: int = 150,
        contamination: float = 0.08,
        anomaly_threshold: float = 0.70,
        random_state: int = 42,
        model_version: str = "v1.0.0",
    ):
        self.n_estimators = n_estimators
        self.contamination = contamination
        self.anomaly_threshold = anomaly_threshold
        self.random_state = random_state
        self.model_version = model_version

        self.model = IsolationForest(
            n_estimators=self.n_estimators,
            contamination=self.contamination,
            random_state=self.random_state,
            n_jobs=-1,
        )

        # Calibration parameters for [0, 1] normalization
        self.min_raw: float = -0.75
        self.max_raw: float = -0.38
        self.is_fitted: bool = False
        self.trained_at: Optional[str] = None
        self.feature_names: List[str] = list(FEATURE_NAMES)

    def fit(self, X: Union[np.ndarray, pd.DataFrame]) -> "FraudIsolationForest":
        """
        Fits the Isolation Forest and computes empirical calibration bounds
        for inverse score normalization.
        """
        if isinstance(X, pd.DataFrame):
            X_mat = FeatureExtractor.dataframe_to_matrix(X)
        else:
            X_mat = np.asarray(X, dtype=np.float64)

        self.model.fit(X_mat)

        # Compute raw scores for calibration: IsolationForest returns negative values
        # where more negative = more anomalous.
        raw_scores = self.model.score_samples(X_mat)
        self.min_raw = float(np.percentile(raw_scores, 0.5))
        self.max_raw = float(np.percentile(raw_scores, 99.5))
        if self.max_raw <= self.min_raw:
            self.max_raw = self.min_raw + 0.1

        self.is_fitted = True
        self.trained_at = datetime.now(timezone.utc).isoformat()
        return self

    def normalize_score(self, raw_score: float) -> float:
        """
        Transforms raw Isolation Forest score (negative) to [0.0, 1.0] anomaly score.
        Higher value = greater anomaly.
        """
        denom = (self.max_raw - self.min_raw) + 1e-7
        score = (self.max_raw - raw_score) / denom
        return float(np.clip(score, 0.0, 1.0))

    def score_to_risk_category(self, score: float) -> str:
        """Maps continuous normalized score to discrete risk categories."""
        if score >= 0.85:
            return "CRITICAL"
        elif score >= 0.70:
            return "HIGH"
        elif score >= 0.45:
            return "MEDIUM"
        else:
            return "LOW"

    def predict_raw(self, X: np.ndarray) -> np.ndarray:
        """Returns normalized anomaly scores for an array of samples."""
        if not self.is_fitted:
            raise RuntimeError("Model is not fitted. Fit or load a trained artifact first.")
        raw_scores = self.model.score_samples(X)
        denom = (self.max_raw - self.min_raw) + 1e-7
        norm_scores = (self.max_raw - raw_scores) / denom
        return np.clip(norm_scores, 0.0, 1.0)

    def predict_features(self, features: Dict[str, float]) -> Dict[str, Any]:
        """
        Generates prediction for a single transaction given its extracted features dict.
        """
        vec = FeatureExtractor.features_to_vector(features).reshape(1, -1)
        score = float(self.predict_raw(vec)[0])
        score = round(score, 4)
        is_anomaly = bool(score >= self.anomaly_threshold)
        risk_category = self.score_to_risk_category(score)

        return {
            "model_version": self.model_version,
            "anomaly_score": score,
            "is_anomaly": is_anomaly,
            "risk_category": risk_category,
            "anomaly_threshold": self.anomaly_threshold,
            "feature_snapshot": features,
            "explanation": (
                f"Statistical anomaly score is {score:.4f} ({risk_category} risk). "
                f"Flagged as statistical anomaly: {is_anomaly}. "
                "Note: Anomaly scores indicate behavioral divergence from historical baselines, "
                "complementing deterministic fraud rules."
            ),
        }

    def get_metadata(self) -> Dict[str, Any]:
        """Returns comprehensive model metadata and operational parameters."""
        return {
            "model_version": self.model_version,
            "algorithm": "IsolationForest",
            "is_fitted": self.is_fitted,
            "trained_at": self.trained_at,
            "feature_names": self.feature_names,
            "feature_count": len(self.feature_names),
            "hyperparameters": {
                "n_estimators": self.n_estimators,
                "contamination": self.contamination,
                "anomaly_threshold": self.anomaly_threshold,
                "random_state": self.random_state,
            },
            "calibration": {
                "min_raw_score": round(self.min_raw, 6),
                "max_raw_score": round(self.max_raw, 6),
                "score_range": "[0.0000, 1.0000]",
                "higher_is_anomalous": True,
            },
            "risk_bands": {
                "LOW": "[0.00, 0.45)",
                "MEDIUM": "[0.45, 0.70)",
                "HIGH": "[0.70, 0.85)",
                "CRITICAL": "[0.85, 1.00]",
            },
        }

    def save(self, artifact_path: str) -> None:
        """Saves model state and calibration bounds using joblib."""
        os.makedirs(os.path.dirname(artifact_path), exist_ok=True)
        bundle = {
            "model": self.model,
            "min_raw": self.min_raw,
            "max_raw": self.max_raw,
            "is_fitted": self.is_fitted,
            "trained_at": self.trained_at,
            "n_estimators": self.n_estimators,
            "contamination": self.contamination,
            "anomaly_threshold": self.anomaly_threshold,
            "random_state": self.random_state,
            "model_version": self.model_version,
            "feature_names": self.feature_names,
        }
        joblib.dump(bundle, artifact_path)

    @classmethod
    def load(cls, artifact_path: str) -> "FraudIsolationForest":
        """Loads fitted model state from joblib artifact."""
        if not os.path.exists(artifact_path):
            raise FileNotFoundError(f"Model artifact not found at: {artifact_path}")

        bundle = joblib.load(artifact_path)
        instance = cls(
            n_estimators=bundle.get("n_estimators", 150),
            contamination=bundle.get("contamination", 0.08),
            anomaly_threshold=bundle.get("anomaly_threshold", 0.70),
            random_state=bundle.get("random_state", 42),
            model_version=bundle.get("model_version", "v1.0.0"),
        )
        instance.model = bundle["model"]
        instance.min_raw = bundle["min_raw"]
        instance.max_raw = bundle["max_raw"]
        instance.is_fitted = bundle["is_fitted"]
        instance.trained_at = bundle.get("trained_at")
        instance.feature_names = bundle.get("feature_names", list(FEATURE_NAMES))
        return instance
