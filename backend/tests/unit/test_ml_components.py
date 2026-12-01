import os
import tempfile
import numpy as np
import pandas as pd
import pytest

from ml.features.feature_extractor import FEATURE_NAMES, FeatureExtractor
from ml.models.isolation_forest_model import FraudIsolationForest
from ml.pipelines.synthetic_data import generate_synthetic_transactions
from ml.pipelines.evaluator import ModelEvaluator


def test_synthetic_data_generation():
    df, y = generate_synthetic_transactions(n_samples=500, anomaly_ratio=0.10, random_state=42)
    assert len(df) == 500
    assert len(y) == 500
    assert set(FEATURE_NAMES).issubset(set(df.columns))
    assert np.sum(y == 1) == 50  # 10% anomalies
    assert np.sum(y == 0) == 450


def test_feature_extractor_vector_ordering():
    features = {
        "amount": 250.0,
        "hist_avg_amount": 100.0,
        "amount_to_avg_ratio": 2.5,
        "hist_std_amount": 25.0,
        "tx_count_24h": 3.0,
        "tx_amount_sum_24h": 450.0,
        "time_since_prev_tx_hours": 4.5,
        "is_new_destination": 1.0,
        "device_sharing_count": 1.0,
        "hour_sin": 0.5,
        "hour_cos": 0.866,
        "is_off_hours": 0.0,
    }
    vec = FeatureExtractor.features_to_vector(features)
    assert len(vec) == len(FEATURE_NAMES)
    assert vec[0] == 250.0
    assert vec[1] == 100.0
    assert vec[2] == 2.5


def test_isolation_forest_fit_and_normalize():
    df, y = generate_synthetic_transactions(n_samples=1000, anomaly_ratio=0.08, random_state=42)
    model = FraudIsolationForest(n_estimators=50, random_state=42, model_version="v_test")
    model.fit(df)

    assert model.is_fitted
    assert model.trained_at is not None

    # Normal sample prediction
    normal_feat = {
        "amount": 50.0,
        "hist_avg_amount": 50.0,
        "amount_to_avg_ratio": 1.0,
        "hist_std_amount": 15.0,
        "tx_count_24h": 2.0,
        "tx_amount_sum_24h": 80.0,
        "time_since_prev_tx_hours": 12.0,
        "is_new_destination": 0.0,
        "device_sharing_count": 1.0,
        "hour_sin": 0.0,
        "hour_cos": 1.0,
        "is_off_hours": 0.0,
    }
    norm_res = model.predict_features(normal_feat)
    assert 0.0 <= norm_res["anomaly_score"] <= 1.0
    assert norm_res["risk_category"] in ["LOW", "MEDIUM"]

    # Extreme anomaly prediction (massive amount, rapid velocity, multi-account device, off-hours)
    anom_feat = {
        "amount": 25000.0,
        "hist_avg_amount": 50.0,
        "amount_to_avg_ratio": 500.0,
        "hist_std_amount": 15.0,
        "tx_count_24h": 35.0,
        "tx_amount_sum_24h": 50000.0,
        "time_since_prev_tx_hours": 0.002,
        "is_new_destination": 1.0,
        "device_sharing_count": 6.0,
        "hour_sin": 0.707,
        "hour_cos": 0.707,
        "is_off_hours": 1.0,
    }
    anom_res = model.predict_features(anom_feat)
    assert 0.0 <= anom_res["anomaly_score"] <= 1.0
    assert anom_res["anomaly_score"] > norm_res["anomaly_score"]
    assert anom_res["risk_category"] in ["HIGH", "CRITICAL"]
    assert anom_res["is_anomaly"] is True


def test_risk_category_mapping():
    model = FraudIsolationForest()
    assert model.score_to_risk_category(0.20) == "LOW"
    assert model.score_to_risk_category(0.44) == "LOW"
    assert model.score_to_risk_category(0.45) == "MEDIUM"
    assert model.score_to_risk_category(0.69) == "MEDIUM"
    assert model.score_to_risk_category(0.70) == "HIGH"
    assert model.score_to_risk_category(0.84) == "HIGH"
    assert model.score_to_risk_category(0.85) == "CRITICAL"
    assert model.score_to_risk_category(0.99) == "CRITICAL"


def test_model_save_and_load():
    df, y = generate_synthetic_transactions(n_samples=500, anomaly_ratio=0.08, random_state=42)
    model = FraudIsolationForest(n_estimators=30, random_state=42, model_version="v_save_load")
    model.fit(df)

    with tempfile.TemporaryDirectory() as tmp_dir:
        artifact_path = os.path.join(tmp_dir, "test_model.joblib")
        model.save(artifact_path)

        assert os.path.exists(artifact_path)
        loaded = FraudIsolationForest.load(artifact_path)
        assert loaded.is_fitted
        assert loaded.model_version == "v_save_load"

        # Predictions must be strictly identical
        test_feat = df.iloc[0].to_dict()
        p1 = model.predict_features(test_feat)
        p2 = loaded.predict_features(test_feat)
        assert p1["anomaly_score"] == p2["anomaly_score"]
        assert p1["risk_category"] == p2["risk_category"]


def test_evaluator_metrics_calculation():
    df, y = generate_synthetic_transactions(n_samples=600, anomaly_ratio=0.10, random_state=42)
    model = FraudIsolationForest(n_estimators=50, random_state=42, model_version="v_eval")
    model.fit(df)

    eval_res = ModelEvaluator.evaluate(model, df, y)
    assert "metrics" in eval_res
    assert "confusion_matrix" in eval_res
    assert "score_separation" in eval_res

    metrics = eval_res["metrics"]
    assert 0.0 <= metrics["precision"] <= 1.0
    assert 0.0 <= metrics["recall"] <= 1.0
    assert 0.0 <= metrics["f1_score"] <= 1.0
    assert 0.0 <= metrics["roc_auc"] <= 1.0
    assert eval_res["score_separation"]["score_delta"] > 0
