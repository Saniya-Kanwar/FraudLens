from typing import Dict, Any, Union
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from ml.features.feature_extractor import FeatureExtractor
from ml.models.isolation_forest_model import FraudIsolationForest


class ModelEvaluator:
    """
    Evaluates anomaly detection performance against ground truth labels.
    Computes rigorous metrics: precision, recall, F1, confusion matrix, ROC-AUC,
    and score separation statistics without fabricated or mocked outputs.
    """

    @staticmethod
    def evaluate(
        model: FraudIsolationForest,
        X_test: Union[np.ndarray, pd.DataFrame],
        y_test: np.ndarray,
    ) -> Dict[str, Any]:
        """
        Evaluates model predictions against binary test labels (0=Normal, 1=Anomaly/Fraud).
        """
        if isinstance(X_test, pd.DataFrame):
            X_mat = FeatureExtractor.dataframe_to_matrix(X_test)
        else:
            X_mat = np.asarray(X_test, dtype=np.float64)

        y_true = np.asarray(y_test, dtype=int)
        scores = model.predict_raw(X_mat)
        threshold = model.anomaly_threshold
        y_pred = (scores >= threshold).astype(int)

        # Confusion matrix calculations
        tp = int(np.sum((y_pred == 1) & (y_true == 1)))
        fp = int(np.sum((y_pred == 1) & (y_true == 0)))
        tn = int(np.sum((y_pred == 0) & (y_true == 0)))
        fn = int(np.sum((y_pred == 0) & (y_true == 1)))

        total = len(y_true)
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

        try:
            auc = float(roc_auc_score(y_true, scores))
        except Exception:
            auc = 0.0

        # Score distributions across classes
        normal_scores = scores[y_true == 0]
        fraud_scores = scores[y_true == 1]

        mean_normal = float(np.mean(normal_scores)) if len(normal_scores) > 0 else 0.0
        mean_fraud = float(np.mean(fraud_scores)) if len(fraud_scores) > 0 else 0.0

        # Risk band breakdown for fraud vs normal
        def count_categories(sc_arr: np.ndarray) -> Dict[str, int]:
            cats = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
            for s in sc_arr:
                cats[model.score_to_risk_category(s)] += 1
            return cats

        normal_cats = count_categories(normal_scores)
        fraud_cats = count_categories(fraud_scores)

        return {
            "model_version": model.model_version,
            "anomaly_threshold": threshold,
            "sample_counts": {
                "total": total,
                "normal": int(np.sum(y_true == 0)),
                "anomalous": int(np.sum(y_true == 1)),
            },
            "confusion_matrix": {
                "true_positives": tp,
                "false_positives": fp,
                "true_negatives": tn,
                "false_negatives": fn,
            },
            "metrics": {
                "precision": round(float(precision), 4),
                "recall": round(float(recall), 4),
                "f1_score": round(float(f1), 4),
                "roc_auc": round(float(auc), 4),
                "accuracy": round(float((tp + tn) / total), 4) if total > 0 else 0.0,
            },
            "score_separation": {
                "mean_normal_score": round(mean_normal, 4),
                "mean_anomaly_score": round(mean_fraud, 4),
                "score_delta": round(mean_fraud - mean_normal, 4),
            },
            "risk_band_distribution": {
                "normal_traffic": normal_cats,
                "anomalous_traffic": fraud_cats,
            },
        }
