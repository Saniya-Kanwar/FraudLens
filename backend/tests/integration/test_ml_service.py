import uuid
from decimal import Decimal
from datetime import datetime, timezone, timedelta
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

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


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_tokens(db: Session):
    admin = User(
        email=f"admin-ml-{uuid.uuid4().hex[:6]}@example.com",
        password_hash=get_password_hash("Admin12345!"),
        full_name="Admin ML Lead",
        role=UserRole.ADMIN,
    )
    analyst = User(
        email=f"analyst-ml-{uuid.uuid4().hex[:6]}@example.com",
        password_hash=get_password_hash("Analyst12345!"),
        full_name="Analyst ML Consumer",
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


@pytest.fixture
def sample_transactions(db: Session):
    customer = Customer(
        external_customer_id=f"CUST-ML-{uuid.uuid4().hex[:6]}",
        first_name="Jane",
        last_name="Doe",
        email="jane.ml@example.com",
        kyc_status=KYCStatus.VERIFIED,
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)

    src_acc = Account(
        customer_id=customer.id,
        account_number=f"ACC-SRC-{uuid.uuid4().hex[:6]}",
        account_type=AccountType.CHECKING,
        currency="USD",
        balance=Decimal("250000.00"),
        status=AccountStatus.ACTIVE,
    )
    dst_acc = Account(
        customer_id=customer.id,
        account_number=f"ACC-DST-{uuid.uuid4().hex[:6]}",
        account_type=AccountType.SAVINGS,
        currency="USD",
        balance=Decimal("5000.00"),
        status=AccountStatus.ACTIVE,
    )
    device = Device(
        customer_id=customer.id,
        device_fingerprint=f"fp-ml-{uuid.uuid4().hex[:8]}",
        device_type="Desktop",
        os="Windows 11",
        is_trusted=True,
    )
    db.add_all([src_acc, dst_acc, device])
    db.commit()
    db.refresh(src_acc)
    db.refresh(dst_acc)
    db.refresh(device)

    now = datetime.now(timezone.utc)

    # 1. Historical normal transactions (to establish normal baseline for source account)
    tx_base = Transaction(
        external_tx_id=f"TX-BASE-{uuid.uuid4().hex[:6]}",
        source_account_id=src_acc.id,
        destination_account_id=dst_acc.id,
        device_id=device.id,
        amount=Decimal("150.00"),
        currency="USD",
        tx_type=TransactionType.TRANSFER,
        channel=TransactionChannel.WEB,
        status=TransactionStatus.COMPLETED,
        tx_timestamp=now - timedelta(hours=5),
    )
    db.add(tx_base)
    db.commit()
    db.refresh(tx_base)

    # 2. Normal recent transaction
    tx_normal = Transaction(
        external_tx_id=f"TX-NORM-{uuid.uuid4().hex[:6]}",
        source_account_id=src_acc.id,
        destination_account_id=dst_acc.id,
        device_id=device.id,
        amount=Decimal("160.00"),
        currency="USD",
        tx_type=TransactionType.TRANSFER,
        channel=TransactionChannel.WEB,
        status=TransactionStatus.PENDING,
        tx_timestamp=now - timedelta(hours=1),
    )

    # 3. Severe anomaly transaction (massive spike, $50,000, 300x historical avg)
    tx_anomaly = Transaction(
        external_tx_id=f"TX-ANOM-{uuid.uuid4().hex[:6]}",
        source_account_id=src_acc.id,
        destination_account_id=None,
        device_id=device.id,
        amount=Decimal("50000.00"),
        currency="USD",
        tx_type=TransactionType.TRANSFER,
        channel=TransactionChannel.API,
        status=TransactionStatus.PENDING,
        tx_timestamp=now,
    )

    db.add_all([tx_normal, tx_anomaly])
    db.commit()
    db.refresh(tx_normal)
    db.refresh(tx_anomaly)

    return {
        "normal_tx": tx_normal,
        "anomaly_tx": tx_anomaly,
        "source_account": src_acc,
        "device": device,
    }


def test_predict_single_transaction_end_to_end(client: TestClient, db: Session, auth_tokens, sample_transactions):
    tx = sample_transactions["anomaly_tx"]
    token = auth_tokens["analyst_token"]

    res = client.post(f"/api/v1/ml/predict/{tx.id}", headers=_bearer(token))
    assert res.status_code == 200
    data = res.json()

    assert data["transaction_id"] == str(tx.id)
    assert "model_version" in data
    assert 0.0 <= data["anomaly_score"] <= 1.0
    assert data["risk_category"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    assert "feature_snapshot" in data
    assert data["feature_snapshot"]["amount"] == 50000.0

    # Verify persisted in database
    db_pred = db.query(ModelPrediction).filter_by(transaction_id=tx.id).first()
    assert db_pred is not None
    assert float(db_pred.anomaly_score) == data["anomaly_score"]
    assert db_pred.risk_category == data["risk_category"]


def test_predict_idempotency(client: TestClient, db: Session, auth_tokens, sample_transactions):
    tx = sample_transactions["normal_tx"]
    token = auth_tokens["analyst_token"]

    # First call
    res1 = client.post(f"/api/v1/ml/predict/{tx.id}", headers=_bearer(token))
    assert res1.status_code == 200

    # Second call for the same transaction & model version
    res2 = client.post(f"/api/v1/ml/predict/{tx.id}", headers=_bearer(token))
    assert res2.status_code == 200
    assert res2.json()["anomaly_score"] == res1.json()["anomaly_score"]

    # Check database: exactly 1 row should exist for this transaction
    count = db.query(ModelPrediction).filter_by(transaction_id=tx.id).count()
    assert count == 1


def test_get_stored_prediction(client: TestClient, db: Session, auth_tokens, sample_transactions):
    tx = sample_transactions["normal_tx"]
    token = auth_tokens["analyst_token"]

    # 1. Non-existent prediction before scoring
    res_none = client.get(f"/api/v1/ml/predictions/{tx.id}", headers=_bearer(token))
    assert res_none.status_code == 404

    # 2. Score transaction
    client.post(f"/api/v1/ml/predict/{tx.id}", headers=_bearer(token))

    # 3. Retrieve stored prediction
    res_get = client.get(f"/api/v1/ml/predictions/{tx.id}", headers=_bearer(token))
    assert res_get.status_code == 200
    assert res_get.json()["transaction_id"] == str(tx.id)
    assert res_get.json()["risk_category"] is not None

    # 4. Auto-generate for unseen transaction
    unseen_id = sample_transactions["anomaly_tx"].id
    res_auto = client.get(f"/api/v1/ml/predictions/{unseen_id}?auto_generate=true", headers=_bearer(token))
    assert res_auto.status_code == 200
    assert res_auto.json()["transaction_id"] == str(unseen_id)


def test_batch_prediction(client: TestClient, db: Session, auth_tokens, sample_transactions):
    tx1 = sample_transactions["normal_tx"].id
    tx2 = sample_transactions["anomaly_tx"].id
    fake_id = uuid.uuid4()
    token = auth_tokens["analyst_token"]

    payload = {
        "transaction_ids": [str(tx1), str(tx2), str(fake_id)],
        "persist": True,
    }
    res = client.post("/api/v1/ml/predict-batch", json=payload, headers=_bearer(token))
    assert res.status_code == 200
    data = res.json()

    assert data["total_requested"] == 3
    assert data["total_successful"] == 2
    assert len(data["predictions"]) == 3

    # Check fake_id has error
    failed = next(p for p in data["predictions"] if p["transaction_id"] == str(fake_id))
    assert failed["error"] is not None
    assert failed["anomaly_score"] is None


def test_statistics_endpoint(client: TestClient, db: Session, auth_tokens, sample_transactions):
    token = auth_tokens["analyst_token"]
    # Score transactions first
    client.post(f"/api/v1/ml/predict/{sample_transactions['normal_tx'].id}", headers=_bearer(token))
    client.post(f"/api/v1/ml/predict/{sample_transactions['anomaly_tx'].id}", headers=_bearer(token))

    res = client.get("/api/v1/ml/statistics", headers=_bearer(token))
    assert res.status_code == 200
    stats = res.json()

    assert stats["total_scored_transactions"] >= 2
    assert "anomaly_rate_percent" in stats
    assert "average_anomaly_score" in stats
    assert "by_risk_category" in stats
    assert "LOW" in stats["by_risk_category"]
    assert "CRITICAL" in stats["by_risk_category"]
    assert len(stats["top_anomalous_transaction_ids"]) >= 1


def test_model_info_endpoint(client: TestClient, auth_tokens):
    token = auth_tokens["analyst_token"]
    res = client.get("/api/v1/ml/model-info", headers=_bearer(token))
    assert res.status_code == 200
    info = res.json()

    assert "active_model" in info
    assert info["active_model"]["algorithm"] == "IsolationForest"
    assert info["active_model"]["feature_count"] == 12
    assert "complementary_architecture_note" in info


def test_model_training_rbac(client: TestClient, auth_tokens):
    analyst_token = auth_tokens["analyst_token"]
    admin_token = auth_tokens["admin_token"]

    train_payload = {
        "n_samples": 1200,
        "anomaly_ratio": 0.08,
        "anomaly_threshold": 0.70,
        "new_version": "v1.1.0",
    }

    # 1. Analyst cannot trigger training (403 Forbidden)
    res_analyst = client.post("/api/v1/ml/train", json=train_payload, headers=_bearer(analyst_token))
    assert res_analyst.status_code == 403

    # 2. Admin can trigger training (200 OK)
    res_admin = client.post("/api/v1/ml/train", json=train_payload, headers=_bearer(admin_token))
    assert res_admin.status_code == 200
    data = res_admin.json()
    assert data["model_version"] == "v1.1.0"
    assert "evaluation" in data
    assert "metrics" in data["evaluation"]
    assert data["evaluation"]["metrics"]["roc_auc"] > 0.80
