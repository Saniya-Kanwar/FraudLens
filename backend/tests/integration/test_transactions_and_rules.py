import uuid
from decimal import Decimal
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.core.jwt import create_access_token
from app.models.user import User
from app.models.customer import Customer, Account, Device, Merchant
from app.models.rule import FraudRule, FraudAlert
from app.models.transaction import Transaction, TransactionGraphEdge
from app.models.enums import (
    UserRole,
    KYCStatus,
    AccountType,
    AccountStatus,
    RiskLevel,
    TransactionType,
    TransactionChannel,
    TransactionStatus,
    RuleSeverity,
    AlertStatus,
)


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _setup_baseline_rules(db: Session, admin_id: uuid.UUID):
    """Seeds the 4 standard baseline rules if not present."""
    rules_data = [
        {
            "rule_code": "RULE-VEL-001",
            "name": "Rapid Transaction Velocity",
            "description": "More than 3 transactions from same account within 60 seconds",
            "severity": RuleSeverity.HIGH,
            "condition_logic": {
                "type": "velocity",
                "window_seconds": 60,
                "max_count": 3,
                "field": "source_account_id",
            },
            "is_active": True,
        },
        {
            "rule_code": "RULE-AMT-001",
            "name": "High Value Transfer Threshold",
            "description": "Single transaction amount >= $10,000",
            "severity": RuleSeverity.MEDIUM,
            "condition_logic": {
                "type": "threshold",
                "field": "amount",
                "operator": ">=",
                "value": 10000.00,
            },
            "is_active": True,
        },
        {
            "rule_code": "RULE-GEO-001",
            "name": "Impossible Travel Velocity",
            "description": "Consecutive transactions speed > 900 km/h",
            "severity": RuleSeverity.CRITICAL,
            "condition_logic": {"type": "geo_velocity", "max_speed_kmh": 900.0},
            "is_active": True,
        },
        {
            "rule_code": "RULE-DEV-001",
            "name": "Unrecognized Untrusted Device High Amount",
            "description": "Untrusted device with amount > $2,500",
            "severity": RuleSeverity.HIGH,
            "condition_logic": {
                "type": "composite",
                "conditions": [
                    {"field": "device.is_trusted", "operator": "==", "value": False},
                    {"field": "amount", "operator": ">", "value": 2500.00},
                ],
            },
            "is_active": True,
        },
    ]
    for r in rules_data:
        existing = db.query(FraudRule).filter_by(rule_code=r["rule_code"]).first()
        if not existing:
            db_rule = FraudRule(
                id=uuid.uuid4(),
                rule_code=r["rule_code"],
                name=r["name"],
                description=r["description"],
                severity=r["severity"],
                condition_logic=r["condition_logic"],
                is_active=r["is_active"],
                created_by=admin_id,
            )
            db.add(db_rule)
    db.commit()


@pytest.fixture
def auth_context(db: Session):
    admin = User(
        email=f"admin-{uuid.uuid4().hex[:6]}@example.com",
        password_hash=get_password_hash("Admin12345!"),
        full_name="Admin Boss",
        role=UserRole.ADMIN,
    )
    analyst = User(
        email=f"analyst-{uuid.uuid4().hex[:6]}@example.com",
        password_hash=get_password_hash("Analyst12345!"),
        full_name="Analyst Agent",
        role=UserRole.ANALYST,
    )
    db.add_all([admin, analyst])
    db.commit()
    db.refresh(admin)
    db.refresh(analyst)

    _setup_baseline_rules(db, admin.id)

    return {
        "admin": admin,
        "analyst": analyst,
        "admin_token": create_access_token(str(admin.id), admin.role.value),
        "analyst_token": create_access_token(str(analyst.id), analyst.role.value),
    }


@pytest.fixture
def banking_entities(db: Session):
    # Customer
    customer = Customer(
        external_customer_id=f"CUST-{uuid.uuid4().hex[:6]}",
        first_name="Arthur",
        last_name="Dent",
        email="arthur@galaxy.org",
        kyc_status=KYCStatus.VERIFIED,
    )
    db.add(customer)
    db.flush()

    # Accounts
    acc1 = Account(
        customer_id=customer.id,
        account_number=f"ACC-{uuid.uuid4().hex[:8]}",
        account_type=AccountType.CHECKING,
        currency="USD",
        balance=Decimal("50000.00"),
    )
    acc2 = Account(
        customer_id=customer.id,
        account_number=f"ACC-{uuid.uuid4().hex[:8]}",
        account_type=AccountType.SAVINGS,
        currency="USD",
        balance=Decimal("20000.00"),
    )

    # Merchant
    merchant = Merchant(
        merchant_name="MegaStore",
        merchant_category_code="5311",
        country_code="USA",
        risk_level=RiskLevel.LOW,
    )

    # Devices: one trusted, one untrusted
    dev_trusted = Device(
        customer_id=customer.id,
        device_fingerprint=f"FP-TRUST-{uuid.uuid4().hex[:6]}",
        is_trusted=True,
    )
    dev_untrusted = Device(
        customer_id=customer.id,
        device_fingerprint=f"FP-UNTRUST-{uuid.uuid4().hex[:6]}",
        is_trusted=False,
    )

    db.add_all([acc1, acc2, merchant, dev_trusted, dev_untrusted])
    db.commit()

    return {
        "customer": customer,
        "acc1": acc1,
        "acc2": acc2,
        "merchant": merchant,
        "dev_trusted": dev_trusted,
        "dev_untrusted": dev_untrusted,
    }


# ─── Tests ────────────────────────────────────────────────────────────────────

def test_threshold_rule_triggers_alert(client: TestClient, auth_context, banking_entities):
    """
    Transactions >= $10,000 must trigger RULE-AMT-001 with MEDIUM severity.
    """
    token = auth_context["analyst_token"]
    acc = banking_entities["acc1"]

    payload = {
        "external_tx_id": f"TX-THR-{uuid.uuid4().hex[:8]}",
        "source_account_id": str(acc.id),
        "amount": 15000.00,
        "currency": "USD",
        "tx_type": "TRANSFER",
        "channel": "WEB",
    }
    res = client.post("/api/v1/transactions/", json=payload, headers=_bearer(token))
    assert res.status_code == 201
    data = res.json()
    assert data["fraud_detected"] is True
    assert len(data["alerts"]) >= 1

    amt_alert = next((a for a in data["alerts"] if "RULE-AMT-001" in a["alert_title"]), None)
    assert amt_alert is not None
    assert amt_alert["severity"] == "MEDIUM"
    assert round(float(amt_alert["risk_score"]), 2) == 0.50
    assert amt_alert["context_data"]["transaction_amount"] == 15000.00


def test_normal_transaction_no_alerts(client: TestClient, auth_context, banking_entities):
    """
    A regular $50 payment on trusted device triggers no fraud alerts.
    """
    token = auth_context["analyst_token"]
    acc = banking_entities["acc1"]
    merchant = banking_entities["merchant"]
    dev = banking_entities["dev_trusted"]

    payload = {
        "external_tx_id": f"TX-NORMAL-{uuid.uuid4().hex[:8]}",
        "source_account_id": str(acc.id),
        "merchant_id": str(merchant.id),
        "device_id": str(dev.id),
        "amount": 50.00,
        "currency": "USD",
        "tx_type": "PAYMENT",
        "channel": "MOBILE_APP",
    }
    res = client.post("/api/v1/transactions/", json=payload, headers=_bearer(token))
    assert res.status_code == 201
    data = res.json()
    assert data["fraud_detected"] is False
    assert len(data["alerts"]) == 0
    assert data["transaction"]["status"] == "COMPLETED"


def test_velocity_rule_triggers_on_rapid_transactions(client: TestClient, auth_context, banking_entities):
    """
    When > 3 transactions occur from same account in 60s, RULE-VEL-001 triggers on the 4th.
    """
    token = auth_context["analyst_token"]
    acc = banking_entities["acc1"]

    # Ingest 3 transactions
    for i in range(3):
        client.post(
            "/api/v1/transactions/",
            json={
                "external_tx_id": f"TX-VEL-{i}-{uuid.uuid4().hex[:6]}",
                "source_account_id": str(acc.id),
                "amount": 10.00 + i,
                "currency": "USD",
                "tx_type": "PAYMENT",
                "channel": "WEB",
            },
            headers=_bearer(token),
        )

    # 4th transaction triggers velocity
    res4 = client.post(
        "/api/v1/transactions/",
        json={
            "external_tx_id": f"TX-VEL-4-{uuid.uuid4().hex[:6]}",
            "source_account_id": str(acc.id),
            "amount": 25.00,
            "currency": "USD",
            "tx_type": "PAYMENT",
            "channel": "WEB",
        },
        headers=_bearer(token),
    )
    assert res4.status_code == 201
    data4 = res4.json()
    assert data4["fraud_detected"] is True
    vel_alert = next((a for a in data4["alerts"] if "RULE-VEL-001" in a["alert_title"]), None)
    assert vel_alert is not None
    assert vel_alert["severity"] == "HIGH"
    assert vel_alert["context_data"]["observed_count"] >= 4


def test_impossible_travel_triggers_critical_alert_and_blocks_tx(
    client: TestClient, auth_context, banking_entities
):
    """
    Tx 1: New York at t0
    Tx 2: London at t0 + 10 mins (~5,500 km in 10 mins = 33,000 km/h > 900 km/h)
    Must trigger RULE-GEO-001 (CRITICAL) and block the transaction (FLAGGED_BLOCKED).
    """
    token = auth_context["analyst_token"]
    acc = banking_entities["acc1"]

    t0 = datetime.now(timezone.utc) - timedelta(minutes=10)
    t1 = datetime.now(timezone.utc)

    # Tx 1: New York
    client.post(
        "/api/v1/transactions/",
        json={
            "external_tx_id": f"TX-GEO-NY-{uuid.uuid4().hex[:6]}",
            "source_account_id": str(acc.id),
            "amount": 100.00,
            "currency": "USD",
            "tx_type": "PAYMENT",
            "channel": "WEB",
            "latitude": 40.7128,
            "longitude": -74.0060,
            "tx_timestamp": t0.isoformat(),
        },
        headers=_bearer(token),
    )

    # Tx 2: London 10 mins later
    res2 = client.post(
        "/api/v1/transactions/",
        json={
            "external_tx_id": f"TX-GEO-LDN-{uuid.uuid4().hex[:6]}",
            "source_account_id": str(acc.id),
            "amount": 200.00,
            "currency": "USD",
            "tx_type": "PAYMENT",
            "channel": "WEB",
            "latitude": 51.5074,
            "longitude": -0.1278,
            "tx_timestamp": t1.isoformat(),
        },
        headers=_bearer(token),
    )
    assert res2.status_code == 201
    data2 = res2.json()
    assert data2["fraud_detected"] is True

    geo_alert = next((a for a in data2["alerts"] if "RULE-GEO-001" in a["alert_title"]), None)
    assert geo_alert is not None
    assert geo_alert["severity"] == "CRITICAL"
    assert round(float(geo_alert["risk_score"]), 2) == 0.95
    assert geo_alert["context_data"]["calculated_speed_kmh"] > 900.0

    # Critical rule blocks transaction
    assert data2["transaction"]["status"] == "FLAGGED_BLOCKED"


def test_composite_device_trust_rule(client: TestClient, auth_context, banking_entities):
    """
    Untrusted device with amount > $2500 triggers RULE-DEV-001.
    Trusted device with amount > $2500 does NOT trigger it.
    """
    token = auth_context["analyst_token"]
    acc = banking_entities["acc1"]
    dev_untrusted = banking_entities["dev_untrusted"]
    dev_trusted = banking_entities["dev_trusted"]

    # 1. Untrusted device
    res_bad = client.post(
        "/api/v1/transactions/",
        json={
            "external_tx_id": f"TX-DEV-BAD-{uuid.uuid4().hex[:6]}",
            "source_account_id": str(acc.id),
            "device_id": str(dev_untrusted.id),
            "amount": 3500.00,
            "currency": "USD",
            "tx_type": "TRANSFER",
            "channel": "WEB",
        },
        headers=_bearer(token),
    )
    assert res_bad.status_code == 201
    dev_alert = next(
        (a for a in res_bad.json()["alerts"] if "RULE-DEV-001" in a["alert_title"]), None
    )
    assert dev_alert is not None
    assert dev_alert["severity"] == "HIGH"

    # 2. Trusted device (same amount)
    res_good = client.post(
        "/api/v1/transactions/",
        json={
            "external_tx_id": f"TX-DEV-GOOD-{uuid.uuid4().hex[:6]}",
            "source_account_id": str(acc.id),
            "device_id": str(dev_trusted.id),
            "amount": 3500.00,
            "currency": "USD",
            "tx_type": "TRANSFER",
            "channel": "WEB",
        },
        headers=_bearer(token),
    )
    assert res_good.status_code == 201
    dev_alert_good = next(
        (a for a in res_good.json()["alerts"] if "RULE-DEV-001" in a["alert_title"]), None
    )
    assert dev_alert_good is None


def test_transaction_idempotency_enforcement(client: TestClient, auth_context, banking_entities):
    """
    Re-ingesting the same external_tx_id must return 409 Conflict.
    """
    token = auth_context["analyst_token"]
    acc = banking_entities["acc1"]
    ext_id = f"TX-DUP-{uuid.uuid4().hex[:8]}"

    payload = {
        "external_tx_id": ext_id,
        "source_account_id": str(acc.id),
        "amount": 100.00,
        "currency": "USD",
        "tx_type": "PAYMENT",
        "channel": "WEB",
    }
    res1 = client.post("/api/v1/transactions/", json=payload, headers=_bearer(token))
    assert res1.status_code == 201

    res2 = client.post("/api/v1/transactions/", json=payload, headers=_bearer(token))
    assert res2.status_code == 409


def test_graph_edges_materialized(client: TestClient, db: Session, auth_context, banking_entities):
    """
    Verifies that when a transaction occurs between account and merchant,
    a corresponding TransactionGraphEdge is created.
    """
    token = auth_context["analyst_token"]
    acc = banking_entities["acc1"]
    merchant = banking_entities["merchant"]

    res = client.post(
        "/api/v1/transactions/",
        json={
            "external_tx_id": f"TX-GRAPH-{uuid.uuid4().hex[:6]}",
            "source_account_id": str(acc.id),
            "merchant_id": str(merchant.id),
            "amount": 750.00,
            "currency": "USD",
            "tx_type": "PAYMENT",
            "channel": "POS_TERMINAL",
        },
        headers=_bearer(token),
    )
    assert res.status_code == 201
    tx_id = res.json()["transaction"]["id"]

    edges = db.query(TransactionGraphEdge).filter_by(transaction_id=tx_id).all()
    assert len(edges) >= 1
    edge = edges[0]
    assert edge.source_entity_type == "ACCOUNT"
    assert edge.target_entity_type == "MERCHANT"
    assert edge.edge_type == "PAID_TO"
    assert edge.weight == Decimal("750.00")


def test_alert_triage_lifecycle(client: TestClient, auth_context, banking_entities):
    """
    Tests alert status updates: NEW -> IN_TRIAGE -> RESOLVED.
    """
    token = auth_context["analyst_token"]
    acc = banking_entities["acc1"]

    # Trigger threshold alert
    res = client.post(
        "/api/v1/transactions/",
        json={
            "external_tx_id": f"TX-TRIAGE-{uuid.uuid4().hex[:6]}",
            "source_account_id": str(acc.id),
            "amount": 12000.00,
            "currency": "USD",
            "tx_type": "TRANSFER",
            "channel": "WIRE_TRANSFER",
        },
        headers=_bearer(token),
    )
    alerts = res.json()["alerts"]
    assert len(alerts) > 0
    alert_id = alerts[0]["id"]

    # 1. Move to IN_TRIAGE
    triage_res = client.post(
        f"/api/v1/alerts/{alert_id}/triage",
        json={"status": "IN_TRIAGE"},
        headers=_bearer(token),
    )
    assert triage_res.status_code == 200
    assert triage_res.json()["status"] == "IN_TRIAGE"

    # 2. Resolve alert
    resolve_res = client.post(
        f"/api/v1/alerts/{alert_id}/triage",
        json={"status": "RESOLVED"},
        headers=_bearer(token),
    )
    assert resolve_res.status_code == 200
    assert resolve_res.json()["status"] == "RESOLVED"
    assert resolve_res.json()["resolved_at"] is not None


def test_rule_management_and_rbac(client: TestClient, auth_context):
    """
    Only ADMIN / SENIOR_INVESTIGATOR can create/edit rules.
    Analyst gets 403.
    """
    admin_token = auth_context["admin_token"]
    analyst_token = auth_context["analyst_token"]

    rule_payload = {
        "rule_code": f"RULE-TEST-{uuid.uuid4().hex[:4].upper()}",
        "name": "Custom Test Rule",
        "description": "Custom rule",
        "severity": "LOW",
        "condition_logic": {"type": "threshold", "value": 50000.0},
        "is_active": True,
    }

    # Analyst cannot create rules
    res_analyst = client.post("/api/v1/rules/", json=rule_payload, headers=_bearer(analyst_token))
    assert res_analyst.status_code == 403

    # Admin can create rules
    res_admin = client.post("/api/v1/rules/", json=rule_payload, headers=_bearer(admin_token))
    assert res_admin.status_code == 201
    rule_id = res_admin.json()["id"]

    # Admin deactivates rule
    patch_res = client.patch(
        f"/api/v1/rules/{rule_id}",
        json={"is_active": False},
        headers=_bearer(admin_token),
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["is_active"] is False


def test_entity_provisioning_endpoints(client: TestClient, auth_context):
    """
    Tests creating a customer, account, and merchant via the entities API.
    """
    token = auth_context["analyst_token"]

    # Customer
    cust_res = client.post(
        "/api/v1/entities/customers",
        json={
            "external_customer_id": f"CUST-API-{uuid.uuid4().hex[:6]}",
            "first_name": "Ford",
            "last_name": "Prefect",
            "email": "ford@betelgeuse.com",
            "kyc_status": "VERIFIED",
        },
        headers=_bearer(token),
    )
    assert cust_res.status_code == 201
    cust_id = cust_res.json()["id"]

    # Account
    acc_res = client.post(
        "/api/v1/entities/accounts",
        json={
            "customer_id": cust_id,
            "account_number": f"ACC-API-{uuid.uuid4().hex[:8]}",
            "account_type": "CHECKING",
            "currency": "USD",
            "balance": 1000.00,
        },
        headers=_bearer(token),
    )
    assert acc_res.status_code == 201
    assert acc_res.json()["balance"] == "1000.00"

    # Merchant
    merch_res = client.post(
        "/api/v1/entities/merchants",
        json={
            "merchant_name": "Galactic Supplies",
            "merchant_category_code": "5999",
            "country_code": "USA",
            "risk_level": "LOW",
        },
        headers=_bearer(token),
    )
    assert merch_res.status_code == 201
    assert merch_res.json()["merchant_name"] == "Galactic Supplies"
