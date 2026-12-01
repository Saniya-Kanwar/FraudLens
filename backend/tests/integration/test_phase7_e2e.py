"""
Phase 7 End-to-End Integration & Transaction Lifecycle Validation Test Suite.

Covers:
  1. Normal transaction (low risk, trusted device, no alerts, graph edge created).
  2. High-value rule-triggered transaction (RULE-AMT-001).
  3. Rapid velocity rule-triggered transaction (RULE-VEL-001).
  4. Machine learning anomaly detection & Isolation Forest scoring.
  5. Dual detection (deterministic rule + ML anomaly) with risk aggregation.
  6. Duplicate transaction prevention (external_tx_id idempotency 409).
  7. Invalid transaction validation (missing accounts, negative amount 404/422).
  8. Failed ML prediction graceful degradation.
  9. Alert generation and deduplication guard.
  10. Case creation from alert (auto-attachment of transactions and alerts).
  11. Full investigation lifecycle (status transition, forensic notes, cryptographic SHA-256 evidence, audit trail).
  12. Database rollback on mid-flight failure.
  13. Security, RBAC authentication, and sensitive data protection.
"""
import uuid
import time
from decimal import Decimal
from datetime import datetime, timezone, timedelta
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.core.jwt import create_access_token
from app.models.user import User, AuditLog
from app.models.customer import Customer, Account, Device, Merchant
from app.models.rule import FraudRule, FraudAlert
from app.models.transaction import Transaction, TransactionGraphEdge
from app.models.case import Case, CaseNote, CaseEvidence, CaseTransaction
from app.models.prediction import ModelPrediction
from app.models.enums import (
    UserRole,
    KYCStatus,
    AccountType,
    AccountStatus,
    TransactionType,
    TransactionChannel,
    TransactionStatus,
    RuleSeverity,
    AlertStatus,
    CaseStatus,
    CasePriority,
)


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def test_setup(db: Session):
    """Provisions a baseline environment with users, rules, entities, and accounts."""
    # 1. Admin & Analyst Users
    admin = User(
        email=f"admin-{uuid.uuid4().hex[:6]}@fl.test",
        password_hash=get_password_hash("Admin12345!"),
        full_name="Chief Admin",
        role=UserRole.ADMIN,
        is_active=True,
    )
    analyst = User(
        email=f"analyst-{uuid.uuid4().hex[:6]}@fl.test",
        password_hash=get_password_hash("Analyst12345!"),
        full_name="Lead Analyst",
        role=UserRole.ANALYST,
        is_active=True,
    )
    db.add_all([admin, analyst])
    db.commit()

    # 2. Baseline Rules
    r_amt = FraudRule(
        rule_code=f"RULE-AMT-{uuid.uuid4().hex[:4].upper()}",
        name="High Value Transfer Threshold",
        description="Single transaction amount >= $10,000",
        severity=RuleSeverity.MEDIUM,
        condition_logic={"type": "threshold", "field": "amount", "operator": ">=", "value": 10000.00},
        is_active=True,
        created_by=admin.id,
    )
    r_vel = FraudRule(
        rule_code=f"RULE-VEL-{uuid.uuid4().hex[:4].upper()}",
        name="Rapid Transaction Velocity",
        description="More than 3 transactions from same account within 60 seconds",
        severity=RuleSeverity.HIGH,
        condition_logic={"type": "velocity", "window_seconds": 60, "max_count": 3, "field": "source_account_id"},
        is_active=True,
        created_by=admin.id,
    )
    db.add_all([r_amt, r_vel])
    db.commit()

    # 3. Customer & Accounts
    cust = Customer(
        external_customer_id=f"CUST-{uuid.uuid4().hex[:6].upper()}",
        first_name="Gordon",
        last_name="Freeman",
        email="gordon.freeman@blackmesa.gov",
        kyc_status=KYCStatus.VERIFIED,
    )
    db.add(cust)
    db.commit()

    acc_src = Account(
        customer_id=cust.id,
        account_number=f"ACC-SRC-{uuid.uuid4().hex[:6].upper()}",
        account_type=AccountType.CHECKING,
        currency="USD",
        balance=Decimal("250000.00"),
        status=AccountStatus.ACTIVE,
    )
    acc_dst = Account(
        customer_id=cust.id,
        account_number=f"ACC-DST-{uuid.uuid4().hex[:6].upper()}",
        account_type=AccountType.SAVINGS,
        currency="USD",
        balance=Decimal("15000.00"),
        status=AccountStatus.ACTIVE,
    )
    dev = Device(
        customer_id=cust.id,
        device_fingerprint=f"fp-trusted-{uuid.uuid4().hex[:8]}",
        device_type="Desktop",
        os="Linux x86_64",
        browser="Firefox 124",
        ip_address="192.0.2.1",
        is_trusted=True,
    )
    merchant = Merchant(
        merchant_name="Black Mesa Supplies",
        merchant_category_code="5045",
        country_code="USA",
        risk_level=RuleSeverity.LOW,
    )
    db.add_all([acc_src, acc_dst, dev, merchant])
    db.commit()

    admin_token = create_access_token(str(admin.id), admin.role.value)
    analyst_token = create_access_token(str(analyst.id), analyst.role.value)

    return {
        "admin": admin,
        "analyst": analyst,
        "admin_token": admin_token,
        "analyst_token": analyst_token,
        "customer": cust,
        "acc_src": acc_src,
        "acc_dst": acc_dst,
        "device": dev,
        "merchant": merchant,
        "r_amt": r_amt,
        "r_vel": r_vel,
    }


# ─── 1. Normal Transaction Test ───────────────────────────────────────────────

def test_e2e_normal_transaction(client: TestClient, db: Session, test_setup: dict):
    env = test_setup
    tx_id = f"TX-NORM-{uuid.uuid4().hex[:8].upper()}"
    payload = {
        "external_tx_id": tx_id,
        "source_account_id": str(env["acc_src"].id),
        "destination_account_id": str(env["acc_dst"].id),
        "device_id": str(env["device"].id),
        "amount": 125.50,
        "currency": "USD",
        "tx_type": "TRANSFER",
        "channel": "WEB",
        "latitude": 37.7749,
        "longitude": -122.4194,
    }

    res = client.post("/api/v1/transactions/", json=payload, headers=_bearer(env["analyst_token"]))
    assert res.status_code == 201
    body = res.json()

    # Ledger entry validation
    assert body["transaction"]["external_tx_id"] == tx_id
    assert body["transaction"]["status"] == "COMPLETED"
    assert body["fraud_detected"] is False
    assert len(body["alerts"]) == 0
    assert body["aggregate_risk_score"] is not None
    assert body["risk_level"] in ("LOW", "MEDIUM")

    # DB Persistence verification
    db_tx = db.query(Transaction).filter_by(external_tx_id=tx_id).first()
    assert db_tx is not None
    assert db_tx.amount == Decimal("125.50")
    assert db_tx.ml_risk_score is not None

    # Graph edge verification
    edges = db.query(TransactionGraphEdge).filter_by(transaction_id=db_tx.id).all()
    assert len(edges) >= 2
    types = {e.edge_type for e in edges}
    assert "TRANSFERRED_TO" in types
    assert "USED_BY_ACCOUNT" in types

    # ML Prediction stored
    pred = db.query(ModelPrediction).filter_by(transaction_id=db_tx.id).first()
    assert pred is not None
    assert pred.model_version is not None
    assert 0.0 <= float(pred.anomaly_score) <= 1.0


# ─── 2. High Value Rule-Triggered Transaction ─────────────────────────────────

def test_e2e_high_risk_rule_triggered(client: TestClient, db: Session, test_setup: dict):
    env = test_setup
    tx_id = f"TX-HIGH-{uuid.uuid4().hex[:8].upper()}"
    payload = {
        "external_tx_id": tx_id,
        "source_account_id": str(env["acc_src"].id),
        "destination_account_id": str(env["acc_dst"].id),
        "device_id": str(env["device"].id),
        "amount": 18500.00,  # Exceeds $10,000 threshold rule
        "currency": "USD",
        "tx_type": "TRANSFER",
        "channel": "API",
    }

    res = client.post("/api/v1/transactions/", json=payload, headers=_bearer(env["analyst_token"]))
    assert res.status_code == 201
    body = res.json()

    assert body["fraud_detected"] is True
    assert len(body["alerts"]) >= 1
    amt_alert = next((a for a in body["alerts"] if a["rule_id"] == str(env["r_amt"].id)), None)
    assert amt_alert is not None
    assert amt_alert["severity"] == "MEDIUM"
    assert amt_alert["status"] == "NEW"
    assert float(amt_alert["risk_score"]) >= 0.50
    assert amt_alert["context_data"]["transaction_amount"] == 18500.00


# ─── 3. Rapid Velocity Rule-Triggered Transaction ─────────────────────────────

def test_e2e_velocity_rule_triggered(client: TestClient, db: Session, test_setup: dict):
    env = test_setup
    src_id = str(env["acc_src"].id)
    dst_id = str(env["acc_dst"].id)

    # Ingest 3 prior transactions rapidly
    for i in range(3):
        res = client.post(
            "/api/v1/transactions/",
            json={
                "external_tx_id": f"TX-VEL-{i}-{uuid.uuid4().hex[:6]}",
                "source_account_id": src_id,
                "destination_account_id": dst_id,
                "amount": 50.00 + i,
                "currency": "USD",
                "tx_type": "TRANSFER",
                "channel": "MOBILE_APP",
            },
            headers=_bearer(env["analyst_token"]),
        )
        assert res.status_code == 201

    # Ingest 4th transaction (exceeds max_count: 3 in window)
    tx4_id = f"TX-VEL-TRIGGER-{uuid.uuid4().hex[:6]}"
    res4 = client.post(
        "/api/v1/transactions/",
        json={
            "external_tx_id": tx4_id,
            "source_account_id": src_id,
            "destination_account_id": dst_id,
            "amount": 200.00,
            "currency": "USD",
            "tx_type": "TRANSFER",
            "channel": "MOBILE_APP",
        },
        headers=_bearer(env["analyst_token"]),
    )
    assert res4.status_code == 201
    body4 = res4.json()
    assert body4["fraud_detected"] is True

    vel_alert = next((a for a in body4["alerts"] if a["rule_id"] == str(env["r_vel"].id)), None)
    assert vel_alert is not None
    assert vel_alert["severity"] == "HIGH"
    assert vel_alert["context_data"]["observed_count"] > 3


# ─── 4. ML Anomaly Detection & Prediction Persistence ─────────────────────────

def test_e2e_ml_anomaly_detection(client: TestClient, db: Session, test_setup: dict):
    env = test_setup
    tx_id = f"TX-ML-{uuid.uuid4().hex[:8].upper()}"

    payload = {
        "external_tx_id": tx_id,
        "source_account_id": str(env["acc_src"].id),
        "destination_account_id": str(env["acc_dst"].id),
        "device_id": str(env["device"].id),
        "amount": 42000.00,
        "currency": "USD",
        "tx_type": "TRANSFER",
        "channel": "API",
    }

    res = client.post("/api/v1/transactions/", json=payload, headers=_bearer(env["analyst_token"]))
    assert res.status_code == 201
    body = res.json()

    assert body["ml_prediction"] is not None
    pred_data = body["ml_prediction"]
    assert "anomaly_score" in pred_data
    assert "risk_category" in pred_data
    assert "feature_snapshot" in pred_data
    assert len(pred_data["feature_snapshot"]) == 12  # 12-feature vector


# ─── 5. Dual Detection & Documented Risk Aggregation ──────────────────────────

def test_e2e_dual_detection_and_aggregation(client: TestClient, db: Session, test_setup: dict):
    env = test_setup
    tx_id = f"TX-DUAL-{uuid.uuid4().hex[:8].upper()}"

    # Large transfer triggering both rule (RULE-AMT-001) and ML scoring
    payload = {
        "external_tx_id": tx_id,
        "source_account_id": str(env["acc_src"].id),
        "destination_account_id": str(env["acc_dst"].id),
        "amount": 75000.00,
        "currency": "USD",
        "tx_type": "TRANSFER",
        "channel": "API",
    }

    res = client.post("/api/v1/transactions/", json=payload, headers=_bearer(env["analyst_token"]))
    assert res.status_code == 201
    body = res.json()

    # Rule alert present
    rule_alert = next((a for a in body["alerts"] if a["rule_id"] == str(env["r_amt"].id)), None)
    assert rule_alert is not None

    # ML score present
    assert body["ml_prediction"] is not None
    ml_score = body["ml_prediction"]["anomaly_score"]

    # Documented aggregation: aggregate_risk_score = max(rule_risk, ml_score)
    expected_agg = max(rule_alert["risk_score"], ml_score)
    assert abs(body["aggregate_risk_score"] - round(expected_agg, 4)) <= 0.01

    # Safety Guard: Confirm anomaly is NOT automatically labeled as confirmed fraud
    db_tx = db.query(Transaction).filter_by(external_tx_id=tx_id).first()
    assert db_tx.status != "CONFIRMED_FRAUD"


# ─── 6. Duplicate Transaction Prevention (Idempotency) ────────────────────────

def test_e2e_duplicate_transaction_prevention(client: TestClient, db: Session, test_setup: dict):
    env = test_setup
    tx_id = f"TX-IDEMP-{uuid.uuid4().hex[:8].upper()}"
    payload = {
        "external_tx_id": tx_id,
        "source_account_id": str(env["acc_src"].id),
        "amount": 350.00,
        "currency": "USD",
        "tx_type": "PAYMENT",
        "channel": "WEB",
    }

    # First attempt: succeeds
    res1 = client.post("/api/v1/transactions/", json=payload, headers=_bearer(env["analyst_token"]))
    assert res1.status_code == 201

    # Second attempt: rejected with 409 Conflict
    res2 = client.post("/api/v1/transactions/", json=payload, headers=_bearer(env["analyst_token"]))
    assert res2.status_code == 409
    assert "already exists" in res2.json()["detail"]


# ─── 7. Invalid Transaction Validation ────────────────────────────────────────

def test_e2e_invalid_transaction_validation(client: TestClient, db: Session, test_setup: dict):
    env = test_setup
    non_existent_id = str(uuid.uuid4())

    # Case A: Missing source account
    res_a = client.post(
        "/api/v1/transactions/",
        json={
            "external_tx_id": f"TX-INV-A-{uuid.uuid4().hex[:6]}",
            "source_account_id": non_existent_id,
            "amount": 100.00,
            "currency": "USD",
            "tx_type": "TRANSFER",
            "channel": "WEB",
        },
        headers=_bearer(env["analyst_token"]),
    )
    assert res_a.status_code == 404
    assert "Source account" in res_a.json()["detail"]

    # Case B: Missing destination account
    res_b = client.post(
        "/api/v1/transactions/",
        json={
            "external_tx_id": f"TX-INV-B-{uuid.uuid4().hex[:6]}",
            "source_account_id": str(env["acc_src"].id),
            "destination_account_id": non_existent_id,
            "amount": 100.00,
            "currency": "USD",
            "tx_type": "TRANSFER",
            "channel": "WEB",
        },
        headers=_bearer(env["analyst_token"]),
    )
    assert res_b.status_code == 404
    assert "Destination account" in res_b.json()["detail"]

    # Case C: Non-positive amount
    res_c = client.post(
        "/api/v1/transactions/",
        json={
            "external_tx_id": f"TX-INV-C-{uuid.uuid4().hex[:6]}",
            "source_account_id": str(env["acc_src"].id),
            "amount": -50.00,
            "currency": "USD",
            "tx_type": "TRANSFER",
            "channel": "WEB",
        },
        headers=_bearer(env["analyst_token"]),
    )
    assert res_c.status_code == 422


# ─── 8. Graceful ML Prediction Failure Handling ───────────────────────────────

def test_e2e_failed_prediction_graceful_handling(client: TestClient, db: Session, test_setup: dict):
    env = test_setup
    tx_id = f"TX-FALLBACK-{uuid.uuid4().hex[:8].upper()}"

    payload = {
        "external_tx_id": tx_id,
        "source_account_id": str(env["acc_src"].id),
        "destination_account_id": str(env["acc_dst"].id),
        "amount": 12000.00,  # Will still trigger rule
        "currency": "USD",
        "tx_type": "TRANSFER",
        "channel": "API",
    }

    # Simulate ML service failure (e.g. disk read error or inference crash)
    with patch("ml.service.ml_service.predict_transaction", side_effect=RuntimeError("Simulated Model IO Failure")):
        res = client.post("/api/v1/transactions/", json=payload, headers=_bearer(env["analyst_token"]))
        assert res.status_code == 201
        body = res.json()

        # Ingestion succeeded despite ML service failure
        assert body["transaction"]["external_tx_id"] == tx_id
        # Rule alert was still evaluated and generated
        assert body["fraud_detected"] is True
        assert len(body["alerts"]) >= 1


# ─── 9. Alert Generation & Deduplication ──────────────────────────────────────

def test_e2e_alert_deduplication(client: TestClient, db: Session, test_setup: dict):
    env = test_setup
    from app.repositories.rule_repo import alert_repo

    tx = Transaction(
        id=uuid.uuid4(),
        external_tx_id=f"TX-ALERT-DEDUP-{uuid.uuid4().hex[:6]}",
        source_account_id=env["acc_src"].id,
        amount=Decimal("15000.00"),
        currency="USD",
        tx_type=TransactionType.TRANSFER,
        channel=TransactionChannel.API,
        status=TransactionStatus.COMPLETED,
        tx_timestamp=datetime.now(timezone.utc),
    )
    db.add(tx)
    db.commit()

    # First alert creation
    a1 = alert_repo.create_alert(
        db=db,
        transaction_id=tx.id,
        alert_title="Threshold Exceeded",
        severity=RuleSeverity.MEDIUM,
        risk_score=0.65,
        context_data={"amount": 15000.00},
        rule_id=env["r_amt"].id,
    )
    db.commit()

    # Attempt duplicate alert creation with same transaction_id & rule_id
    a2 = alert_repo.create_alert(
        db=db,
        transaction_id=tx.id,
        alert_title="Threshold Exceeded",
        severity=RuleSeverity.MEDIUM,
        risk_score=0.65,
        context_data={"amount": 15000.00},
        rule_id=env["r_amt"].id,
    )
    db.commit()

    assert a1.id == a2.id
    total_alerts = db.query(FraudAlert).filter_by(transaction_id=tx.id, rule_id=env["r_amt"].id).count()
    assert total_alerts == 1


# ─── 10. Case Creation from Alert ─────────────────────────────────────────────

def test_e2e_case_creation_from_alert(client: TestClient, db: Session, test_setup: dict):
    env = test_setup

    # Create high-value transaction triggering an alert
    tx_id = f"TX-FOR-CASE-{uuid.uuid4().hex[:8].upper()}"
    res = client.post(
        "/api/v1/transactions/",
        json={
            "external_tx_id": tx_id,
            "source_account_id": str(env["acc_src"].id),
            "destination_account_id": str(env["acc_dst"].id),
            "amount": 25000.00,
            "currency": "USD",
            "tx_type": "TRANSFER",
            "channel": "API",
        },
        headers=_bearer(env["analyst_token"]),
    )
    assert res.status_code == 201
    body = res.json()
    alert_id = body["alerts"][0]["id"]
    tx_uuid = body["transaction"]["id"]

    # Open investigation case referencing this alert
    case_payload = {
        "title": "Suspicious Large Transfer Ring Investigation",
        "description": "Multi-hop disbursement exceeding threshold.",
        "priority": "HIGH",
        "alert_ids": [alert_id],
        "assigned_to_user_id": str(env["analyst"].id),
    }

    res_case = client.post("/api/v1/cases/", json=case_payload, headers=_bearer(env["analyst_token"]))
    assert res_case.status_code == 201
    case_data = res_case.json()

    assert case_data["title"] == case_payload["title"]
    assert case_data["priority"] == "HIGH"
    assert case_data["status"] == "NEW"
    assert float(case_data["total_fraud_amount"]) == 25000.00

    # Verify alert linkage in database
    db_alert = db.query(FraudAlert).filter_by(id=alert_id).first()
    assert str(db_alert.case_id) == case_data["id"]

    # Verify transaction auto-attached to case
    case_txs = db.query(CaseTransaction).filter_by(case_id=case_data["id"]).all()
    assert len(case_txs) == 1
    assert str(case_txs[0].transaction_id) == tx_uuid


# ─── 11. Full Investigation Lifecycle ─────────────────────────────────────────

def test_e2e_investigation_lifecycle(client: TestClient, db: Session, test_setup: dict):
    env = test_setup

    # 1. Create Case
    res_c = client.post(
        "/api/v1/cases/",
        json={
            "title": "Forensic Mule Account Investigation",
            "description": "Detecting suspicious velocity behavior.",
            "priority": "URGENT",
        },
        headers=_bearer(env["analyst_token"]),
    )
    assert res_c.status_code == 201
    case_id = res_c.json()["id"]

    # 2. Transition status: NEW -> UNDER_INVESTIGATION
    res_u1 = client.patch(
        f"/api/v1/cases/{case_id}",
        json={"status": "UNDER_INVESTIGATION"},
        headers=_bearer(env["analyst_token"]),
    )
    assert res_u1.status_code == 200
    assert res_u1.json()["status"] == "UNDER_INVESTIGATION"

    # 3. Add Forensic Note
    res_note = client.post(
        f"/api/v1/cases/{case_id}/notes",
        json={
            "content": "Forensic analysis: confirmed rapid burst disbursements routed through proxy.",
            "is_internal": True,
        },
        headers=_bearer(env["analyst_token"]),
    )
    assert res_note.status_code == 201
    assert "proxy" in res_note.json()["content"]

    # 4. Attach Cryptographic Evidence (with SHA-256)
    evidence_sha256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    res_ev = client.post(
        f"/api/v1/cases/{case_id}/evidence",
        json={
            "file_name": "network_trace_pcap.pcap",
            "file_url": "https://vault.fraudlens.internal/evidence/trace_01.pcap",
            "file_hash": evidence_sha256,
            "file_size_bytes": 2048576,
            "evidence_type": "PCAP_TRACE",
            "description": "Network packet capture with spoofed headers",
        },
        headers=_bearer(env["analyst_token"]),
    )
    assert res_ev.status_code == 201
    assert res_ev.json()["file_hash"] == evidence_sha256

    # 5. Retrieve Full Dossier
    res_dos = client.get(f"/api/v1/cases/{case_id}", headers=_bearer(env["analyst_token"]))
    assert res_dos.status_code == 200
    dos_data = res_dos.json()
    assert len(dos_data["notes"]) >= 1
    assert len(dos_data["evidence"]) >= 1

    # 6. Resolve Case: RESOLVED_CONFIRMED_FRAUD
    res_resolve = client.patch(
        f"/api/v1/cases/{case_id}",
        json={
            "status": "RESOLVED_CONFIRMED_FRAUD",
            "closed_reason": "Confirmed syndicated mule operations.",
        },
        headers=_bearer(env["analyst_token"]),
    )
    assert res_resolve.status_code == 200
    assert res_resolve.json()["status"] == "RESOLVED_CONFIRMED_FRAUD"

    # 7. Audit log verification
    audits = db.query(AuditLog).filter_by(resource_id=case_id).all()
    actions = {a.action for a in audits}
    assert "CASE_CREATED" in actions
    assert "CASE_UPDATED" in actions
    assert "CASE_NOTE_ADDED" in actions
    assert "CASE_EVIDENCE_UPLOADED" in actions


# ─── 12. Database Rollback on Failure ─────────────────────────────────────────

def test_e2e_database_rollback_on_failure(client: TestClient, db: Session, test_setup: dict):
    env = test_setup
    tx_id = f"TX-FAIL-ROLLBACK-{uuid.uuid4().hex[:6]}"

    # Simulate an error during rule engine evaluation
    with patch("app.services.rule_engine.rule_engine.evaluate_transaction", side_effect=Exception("Database connection terminated")):
        res = client.post(
            "/api/v1/transactions/",
            json={
                "external_tx_id": tx_id,
                "source_account_id": str(env["acc_src"].id),
                "amount": 999.00,
                "currency": "USD",
                "tx_type": "TRANSFER",
                "channel": "API",
            },
            headers=_bearer(env["analyst_token"]),
        )
        assert res.status_code == 500

    # Verify complete rollback: zero dirty or orphaned records
    orphaned_tx = db.query(Transaction).filter_by(external_tx_id=tx_id).first()
    assert orphaned_tx is None


# ─── 13. Security, RBAC & Sensitive Data Protection ───────────────────────────

def test_e2e_security_and_authorization(client: TestClient, db: Session, test_setup: dict):
    env = test_setup
    tx_payload = {
        "external_tx_id": f"TX-SEC-{uuid.uuid4().hex[:6]}",
        "source_account_id": str(env["acc_src"].id),
        "amount": 100.00,
        "currency": "USD",
        "tx_type": "TRANSFER",
        "channel": "API",
    }

    # Unauthenticated request rejected
    res_unauth = client.post("/api/v1/transactions/", json=tx_payload)
    assert res_unauth.status_code == 401

    # Sensitive data protection: password hashes or JWT secrets must not leak in JSON responses
    res_ok = client.post("/api/v1/transactions/", json=tx_payload, headers=_bearer(env["analyst_token"]))
    assert res_ok.status_code == 201
    text_content = res_ok.text
    assert "password_hash" not in text_content
    assert "secret_key" not in text_content
