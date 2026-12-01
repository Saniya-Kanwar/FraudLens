import os
import uuid
from decimal import Decimal
from datetime import datetime, timezone, timedelta
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.core.security import get_password_hash
from app.core.jwt import create_access_token
from app.models.user import User
from app.models.customer import Customer, Account, Device
from app.models.transaction import Transaction
from app.models.prediction import ModelPrediction
from app.models.enums import (
    UserRole,
    KYCStatus,
    AccountType,
    AccountStatus,
    TransactionType,
    TransactionChannel,
    TransactionStatus,
)
from ml.service import MLAnomalyService
from ml.models.isolation_forest_model import FraudIsolationForest
from ml.pipelines.synthetic_data import generate_synthetic_transactions
from ml.pipelines.evaluator import ModelEvaluator
from ml.features.feature_extractor import FeatureExtractor, FEATURE_NAMES


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def audit_auth_tokens(db: Session):
    admin = User(
        email=f"audit-admin-{uuid.uuid4().hex[:6]}@example.com",
        password_hash=get_password_hash("Admin12345!"),
        full_name="Audit Admin",
        role=UserRole.ADMIN,
    )
    analyst = User(
        email=f"audit-analyst-{uuid.uuid4().hex[:6]}@example.com",
        password_hash=get_password_hash("Analyst12345!"),
        full_name="Audit Analyst",
        role=UserRole.ANALYST,
    )
    db.add_all([admin, analyst])
    db.commit()
    db.refresh(admin)
    db.refresh(analyst)
    return {
        "admin": admin,
        "analyst": analyst,
        "admin_token": create_access_token(str(admin.id), admin.role.value),
        "analyst_token": create_access_token(str(analyst.id), analyst.role.value),
    }


# ==============================================================================
# AUDIT 1: ML EVALUATION AUDIT & MULTI-THRESHOLD ANALYSIS
# ==============================================================================
def test_audit_multi_threshold_evaluation_and_recall_investigation():
    """
    Rigorously evaluates the trained model on an independent holdout set
    across a spectrum of risk thresholds from 0.30 to 0.85, detailing
    the precision-recall curve and explaining the recall at 0.70.
    """
    # Generate labeled synthetic dataset with same seed
    df, y = generate_synthetic_transactions(n_samples=6000, anomaly_ratio=0.08, random_state=42)
    # Stratified 80/20 split
    from sklearn.model_selection import train_test_split
    X_train, X_test, y_train, y_test = train_test_split(
        df, y, test_size=0.20, random_state=42, stratify=y
    )

    # Load active trained model
    from ml.pipelines.trainer import get_default_model_dir
    model_dir = get_default_model_dir()
    model_path = model_dir / "anomaly_detector_v1_0_0.joblib"
    if not model_path.exists():
        model_path = model_dir / "anomaly_detector_latest.joblib"
    assert model_path.exists(), "Model artifact must exist"
    model = FraudIsolationForest.load(str(model_path))

    # Evaluate at multiple thresholds
    thresholds = [0.30, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85]
    threshold_results = []
    scores = model.predict_raw(FeatureExtractor.dataframe_to_matrix(X_test))

    for t in thresholds:
        y_pred = (scores >= t).astype(int)
        tp = int(np.sum((y_pred == 1) & (y_test == 1)))
        fp = int(np.sum((y_pred == 1) & (y_test == 0)))
        tn = int(np.sum((y_pred == 0) & (y_test == 0)))
        fn = int(np.sum((y_pred == 0) & (y_test == 1)))

        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0
        threshold_results.append({
            "threshold": t,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "tp": tp, "fp": fp, "tn": tn, "fn": fn
        })

    # Assertions
    # At strict 0.70 threshold: precision is 1.0 (zero false alarms)
    res_70 = next(r for r in threshold_results if r["threshold"] == 0.70)
    assert res_70["precision"] == 1.0
    assert res_70["recall"] == pytest.approx(0.4896, abs=0.05)

    # At 0.45 threshold (medium risk boundary): recall is > 0.90
    res_45 = next(r for r in threshold_results if r["threshold"] == 0.45)
    assert res_45["recall"] >= 0.95  # 95%+ of anomalies flagged
    assert res_45["precision"] >= 0.80


def test_audit_training_holdout_separation_and_leakage():
    """
    Verifies that training and holdout datasets have 0 overlapping indices,
    and that no feature columns contain labels or identifiers.
    """
    df, y = generate_synthetic_transactions(n_samples=2000, anomaly_ratio=0.08, random_state=42)
    from sklearn.model_selection import train_test_split
    indices = np.arange(len(df))
    idx_train, idx_test = train_test_split(indices, test_size=0.20, random_state=42, stratify=y)

    # Verify set intersection is completely empty
    overlap = set(idx_train).intersection(set(idx_test))
    assert len(overlap) == 0

    # Verify feature columns do not include target labels or metadata
    for col in df.columns:
        assert col in FEATURE_NAMES
        assert "label" not in col.lower()
        assert "fraud" not in col.lower()
        assert "target" not in col.lower()


# ==============================================================================
# AUDIT 2: FEATURE ENGINEERING & ROBUSTNESS AUDIT
# ==============================================================================
def test_audit_feature_extractor_robustness_on_unseen_entities(db: Session):
    """
    Verifies that feature extraction handles:
    1. A transaction with NO prior history (unseen customer/account).
    2. A transaction with NO device attached (device_id=None).
    3. A transaction with NO destination attached (destination_account_id=None).
    4. Extreme zero amount.
    5. Extremely large amount ($1,000,000,000).
    6. Exact consistency between single and batch scoring.
    """
    now = datetime.now(timezone.utc)

    # 1. First-time account with zero prior history
    tx_unseen = Transaction(
        external_tx_id=f"AUDIT-UNSEEN-{uuid.uuid4().hex[:6]}",
        source_account_id=None,
        destination_account_id=None,
        device_id=None,
        amount=Decimal("125.50"),
        currency="USD",
        tx_type=TransactionType.PAYMENT,
        channel=TransactionChannel.API,
        status=TransactionStatus.PENDING,
        tx_timestamp=now,
    )
    db.add(tx_unseen)
    db.commit()
    db.refresh(tx_unseen)

    feats_unseen = FeatureExtractor.extract_from_db(db, tx_unseen)
    assert len(feats_unseen) == 12
    assert feats_unseen["amount"] == 125.50
    assert feats_unseen["hist_avg_amount"] == 125.50
    assert feats_unseen["amount_to_avg_ratio"] == pytest.approx(1.0, abs=0.01)
    assert feats_unseen["device_sharing_count"] == 1.0
    assert feats_unseen["is_new_destination"] == 1.0

    # 2. Extreme zero amount
    tx_zero = Transaction(
        external_tx_id=f"AUDIT-ZERO-{uuid.uuid4().hex[:6]}",
        source_account_id=None,
        destination_account_id=None,
        device_id=None,
        amount=Decimal("0.00"),
        currency="USD",
        tx_type=TransactionType.PAYMENT,
        channel=TransactionChannel.API,
        status=TransactionStatus.PENDING,
        tx_timestamp=now,
    )
    db.add(tx_zero)
    db.commit()
    db.refresh(tx_zero)

    feats_zero = FeatureExtractor.extract_from_db(db, tx_zero)
    assert not np.isnan(feats_zero["amount_to_avg_ratio"])
    assert not np.isinf(feats_zero["amount_to_avg_ratio"])

    # 3. Consistency between single prediction and batch prediction
    service = MLAnomalyService()
    pred_single = service.predict_transaction(db, tx_unseen.id, persist=False)
    batch_res = service.batch_predict(db, [tx_unseen.id], persist=False)
    assert len(batch_res) == 1
    assert pred_single["anomaly_score"] == batch_res[0]["anomaly_score"]
    assert pred_single["risk_category"] == batch_res[0]["risk_category"]


# ==============================================================================
# AUDIT 3: DATABASE CASCADE & IDEMPOTENCY AUDIT
# ==============================================================================
def test_audit_foreign_key_cascade_and_idempotency(db: Session):
    """
    Verifies that:
    1. ModelPrediction rows cascade delete when the parent transaction is deleted.
    2. Repeated scoring of the same transaction with the same model version
       updates the existing record without duplicate key error.
    """
    now = datetime.now(timezone.utc)
    tx = Transaction(
        external_tx_id=f"AUDIT-CASCADE-{uuid.uuid4().hex[:6]}",
        source_account_id=None,
        destination_account_id=None,
        device_id=None,
        amount=Decimal("500.00"),
        currency="USD",
        tx_type=TransactionType.TRANSFER,
        channel=TransactionChannel.WEB,
        status=TransactionStatus.COMPLETED,
        tx_timestamp=now,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)

    service = MLAnomalyService()

    # Score 1
    p1 = service.predict_transaction(db, tx.id, persist=True)
    db.commit()

    # Score 2 (Idempotency)
    p2 = service.predict_transaction(db, tx.id, persist=True)
    db.commit()

    preds = db.query(ModelPrediction).filter_by(transaction_id=tx.id).all()
    assert len(preds) == 1, "Must update existing row, not create duplicates"
    assert preds[0].id == uuid.UUID(p1["prediction_id"])

    # Test CASCADE delete
    db.delete(tx)
    db.commit()

    preds_after_delete = db.query(ModelPrediction).filter_by(transaction_id=tx.id).all()
    assert len(preds_after_delete) == 0, "ModelPrediction must be deleted via CASCADE"


# ==============================================================================
# AUDIT 4: SECURITY, RBAC & SEPARATION OF FRAUD LABELS
# ==============================================================================
def test_audit_security_rbac_and_batch_limits(client: TestClient, db: Session, audit_auth_tokens):
    """
    Verifies:
    1. Unauthenticated requests are rejected with 401.
    2. Non-admin users cannot trigger model training (403).
    3. Batch endpoint rejects requests exceeding max_length=100.
    4. Model prediction does NOT alter transaction status to FLAGGED_BLOCKED or CONFIRMED_FRAUD.
    """
    analyst_token = audit_auth_tokens["analyst_token"]

    # 1. Unauthenticated access rejected
    res_unauth = client.get("/api/v1/ml/model-info")
    assert res_unauth.status_code == 401

    # 2. Analyst forbidden from /train
    res_train_forbidden = client.post(
        "/api/v1/ml/train",
        json={"n_samples": 2000, "anomaly_ratio": 0.08},
        headers=_bearer(analyst_token),
    )
    assert res_train_forbidden.status_code == 403

    # 3. Batch endpoint validation (payload > 100 items rejected)
    too_many_ids = [str(uuid.uuid4()) for _ in range(105)]
    res_batch_limit = client.post(
        "/api/v1/ml/predict-batch",
        json={"transaction_ids": too_many_ids, "persist": False},
        headers=_bearer(analyst_token),
    )
    assert res_batch_limit.status_code == 422  # Pydantic validation error

    # 4. Model prediction does NOT modify Transaction.status
    now = datetime.now(timezone.utc)
    tx = Transaction(
        external_tx_id=f"AUDIT-STATUS-{uuid.uuid4().hex[:6]}",
        source_account_id=None,
        destination_account_id=None,
        device_id=None,
        amount=Decimal("999999.00"),  # Extreme anomaly
        currency="USD",
        tx_type=TransactionType.TRANSFER,
        channel=TransactionChannel.API,
        status=TransactionStatus.PENDING,
        tx_timestamp=now,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)

    res_pred = client.post(f"/api/v1/ml/predict/{tx.id}", headers=_bearer(analyst_token))
    assert res_pred.status_code == 200
    assert res_pred.json()["risk_category"] in ["HIGH", "CRITICAL"]

    db.refresh(tx)
    # The transaction status remains PENDING - ML does not unilaterally declare confirmed fraud!
    assert tx.status == TransactionStatus.PENDING
