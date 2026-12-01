import uuid
from decimal import Decimal
from datetime import datetime, timezone
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.core.jwt import create_access_token
from app.models.user import User, AuditLog
from app.models.customer import Customer, Account, Device, Merchant
from app.models.case import Case, CaseTransaction, CaseNote, CaseEvidence
from app.models.transaction import Transaction, TransactionGraphEdge
from app.models.rule import FraudAlert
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
    CasePriority,
    CaseStatus,
)


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def case_test_env(db: Session):
    # Investigator User
    investigator = User(
        email=f"inv-{uuid.uuid4().hex[:6]}@example.com",
        password_hash=get_password_hash("Investigator123!"),
        full_name="Sherlock Holmes",
        role=UserRole.SENIOR_INVESTIGATOR,
    )
    db.add(investigator)
    db.commit()
    db.refresh(investigator)

    token = create_access_token(str(investigator.id), investigator.role.value)

    # Customer and Accounts
    cust = Customer(
        external_customer_id=f"CUST-CASE-{uuid.uuid4().hex[:6]}",
        first_name="John",
        last_name="Watson",
        kyc_status=KYCStatus.VERIFIED,
    )
    db.add(cust)
    db.flush()

    acc1 = Account(
        customer_id=cust.id,
        account_number=f"ACC-CASE-1-{uuid.uuid4().hex[:6]}",
        balance=Decimal("25000.00"),
    )
    acc2 = Account(
        customer_id=cust.id,
        account_number=f"ACC-CASE-2-{uuid.uuid4().hex[:6]}",
        balance=Decimal("15000.00"),
    )
    acc3 = Account(
        customer_id=cust.id,
        account_number=f"ACC-CASE-3-{uuid.uuid4().hex[:6]}",
        balance=Decimal("5000.00"),
    )
    merchant = Merchant(
        merchant_name="Offshore Exchange",
        merchant_category_code="6051",
        risk_level=RiskLevel.HIGH,
    )
    db.add_all([acc1, acc2, acc3, merchant])
    db.commit()

    return {
        "user": investigator,
        "token": token,
        "customer": cust,
        "acc1": acc1,
        "acc2": acc2,
        "acc3": acc3,
        "merchant": merchant,
    }


# ─── Case Lifecycle Tests ─────────────────────────────────────────────────────

def test_create_case_and_dossier(client: TestClient, case_test_env):
    token = case_test_env["token"]
    user = case_test_env["user"]

    payload = {
        "title": "Mule Ring Operation London",
        "description": "Suspicious account layering activity observed across accounts",
        "priority": "HIGH",
        "assigned_to_user_id": str(user.id),
    }

    res = client.post("/api/v1/cases/", json=payload, headers=_bearer(token))
    assert res.status_code == 201
    data = res.json()
    assert data["title"] == payload["title"]
    assert data["case_number"].startswith("CASE-")
    assert data["status"] == "NEW"
    assert data["priority"] == "HIGH"
    assert data["assigned_to_user_id"] == str(user.id)
    assert float(data["total_fraud_amount"]) == 0.0


def test_create_case_with_linked_alert(client: TestClient, db: Session, case_test_env):
    token = case_test_env["token"]
    user = case_test_env["user"]
    acc = case_test_env["acc1"]

    # 1. Create a transaction and an alert in DB
    tx = Transaction(
        external_tx_id=f"TX-ALERT-LINK-{uuid.uuid4().hex[:6]}",
        source_account_id=acc.id,
        amount=Decimal("18500.00"),
        currency="USD",
        tx_type=TransactionType.TRANSFER,
        channel=TransactionChannel.WIRE_TRANSFER,
        status=TransactionStatus.COMPLETED,
        tx_timestamp=datetime.now(timezone.utc),
    )
    db.add(tx)
    db.flush()

    alert = FraudAlert(
        transaction_id=tx.id,
        alert_title="Large Wire Transfer Spike",
        severity=RuleSeverity.HIGH,
        risk_score=Decimal("0.8500"),
        status=AlertStatus.NEW,
    )
    db.add(alert)
    db.commit()

    # 2. Create case linking this alert
    case_payload = {
        "title": "Wire Transfer Investigation",
        "description": "Triggered by alert for review",
        "priority": "URGENT",
        "alert_ids": [str(alert.id)],
    }
    res = client.post("/api/v1/cases/", json=case_payload, headers=_bearer(token))
    assert res.status_code == 201
    case_id = res.json()["id"]

    # 3. Check full dossier: alert is linked, transaction auto-attached, total amount updated
    dossier_res = client.get(f"/api/v1/cases/{case_id}", headers=_bearer(token))
    assert dossier_res.status_code == 200
    dossier = dossier_res.json()
    assert float(dossier["total_fraud_amount"]) == 18500.00
    assert len(dossier["alerts"]) == 1
    assert dossier["alerts"][0]["id"] == str(alert.id)
    assert len(dossier["case_transactions"]) == 1
    assert dossier["case_transactions"][0]["transaction_id"] == str(tx.id)


def test_case_status_workflow_and_closure(client: TestClient, case_test_env):
    token = case_test_env["token"]

    # 1. Create case
    res = client.post(
        "/api/v1/cases/",
        json={"title": "Status Workflow Case", "priority": "MEDIUM"},
        headers=_bearer(token),
    )
    case_id = res.json()["id"]

    # 2. Transition to UNDER_INVESTIGATION
    patch_res = client.patch(
        f"/api/v1/cases/{case_id}",
        json={"status": "UNDER_INVESTIGATION"},
        headers=_bearer(token),
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "UNDER_INVESTIGATION"

    # 3. Resolve case as CONFIRMED_FRAUD (should automatically set closed_at and closed_reason)
    resolve_res = client.patch(
        f"/api/v1/cases/{case_id}",
        json={
            "status": "RESOLVED_CONFIRMED_FRAUD",
            "closed_reason": "Confirmed stolen identity mule operation",
        },
        headers=_bearer(token),
    )
    assert resolve_res.status_code == 200
    resolved_case = resolve_res.json()
    assert resolved_case["status"] == "RESOLVED_CONFIRMED_FRAUD"
    assert resolved_case["closed_at"] is not None
    assert resolved_case["closed_reason"] == "Confirmed stolen identity mule operation"


def test_attach_and_detach_transactions(client: TestClient, db: Session, case_test_env):
    token = case_test_env["token"]
    acc = case_test_env["acc1"]

    # Create 2 transactions
    tx1 = Transaction(
        external_tx_id=f"TX-ATT-1-{uuid.uuid4().hex[:6]}",
        source_account_id=acc.id,
        amount=Decimal("5000.00"),
        currency="USD",
        tx_type=TransactionType.PAYMENT,
        channel=TransactionChannel.WEB,
        status=TransactionStatus.COMPLETED,
        tx_timestamp=datetime.now(timezone.utc),
    )
    tx2 = Transaction(
        external_tx_id=f"TX-ATT-2-{uuid.uuid4().hex[:6]}",
        source_account_id=acc.id,
        amount=Decimal("7500.00"),
        currency="USD",
        tx_type=TransactionType.PAYMENT,
        channel=TransactionChannel.WEB,
        status=TransactionStatus.COMPLETED,
        tx_timestamp=datetime.now(timezone.utc),
    )
    db.add_all([tx1, tx2])
    db.commit()

    # Create case
    case_res = client.post(
        "/api/v1/cases/",
        json={"title": "Transaction Attachment Case", "priority": "HIGH"},
        headers=_bearer(token),
    )
    case_id = case_res.json()["id"]

    # Attach tx1 ($5,000)
    att1_res = client.post(
        f"/api/v1/cases/{case_id}/transactions",
        json={"transaction_id": str(tx1.id), "notes": "First fraudulent transaction"},
        headers=_bearer(token),
    )
    assert att1_res.status_code == 201

    dossier1 = client.get(f"/api/v1/cases/{case_id}", headers=_bearer(token)).json()
    assert float(dossier1["total_fraud_amount"]) == 5000.00

    # Attach tx2 ($7,500) -> Total $12,500
    att2_res = client.post(
        f"/api/v1/cases/{case_id}/transactions",
        json={"transaction_id": str(tx2.id), "notes": "Second fraudulent transaction"},
        headers=_bearer(token),
    )
    assert att2_res.status_code == 201

    dossier2 = client.get(f"/api/v1/cases/{case_id}", headers=_bearer(token)).json()
    assert float(dossier2["total_fraud_amount"]) == 12500.00

    # Detach tx1 ($5,000) -> Total decreases to $7,500
    detach_res = client.delete(
        f"/api/v1/cases/{case_id}/transactions/{tx1.id}", headers=_bearer(token)
    )
    assert detach_res.status_code == 200

    dossier3 = client.get(f"/api/v1/cases/{case_id}", headers=_bearer(token)).json()
    assert float(dossier3["total_fraud_amount"]) == 7500.00
    assert len(dossier3["case_transactions"]) == 1


def test_duplicate_transaction_attachment_conflict(client: TestClient, db: Session, case_test_env):
    token = case_test_env["token"]
    acc = case_test_env["acc1"]

    tx = Transaction(
        external_tx_id=f"TX-ATT-DUP-{uuid.uuid4().hex[:6]}",
        source_account_id=acc.id,
        amount=Decimal("1000.00"),
        currency="USD",
        tx_type=TransactionType.PAYMENT,
        channel=TransactionChannel.WEB,
        status=TransactionStatus.COMPLETED,
        tx_timestamp=datetime.now(timezone.utc),
    )
    db.add(tx)
    db.commit()

    case_res = client.post(
        "/api/v1/cases/",
        json={"title": "Duplicate Check Case", "priority": "LOW"},
        headers=_bearer(token),
    )
    case_id = case_res.json()["id"]

    # First attach succeeds
    res1 = client.post(
        f"/api/v1/cases/{case_id}/transactions",
        json={"transaction_id": str(tx.id)},
        headers=_bearer(token),
    )
    assert res1.status_code == 201

    # Second attach returns 409 Conflict
    res2 = client.post(
        f"/api/v1/cases/{case_id}/transactions",
        json={"transaction_id": str(tx.id)},
        headers=_bearer(token),
    )
    assert res2.status_code == 409


def test_case_notes_and_evidence(client: TestClient, case_test_env):
    token = case_test_env["token"]

    case_res = client.post(
        "/api/v1/cases/",
        json={"title": "Evidence and Notes Case", "priority": "HIGH"},
        headers=_bearer(token),
    )
    case_id = case_res.json()["id"]

    # 1. Add Note
    note_res = client.post(
        f"/api/v1/cases/{case_id}/notes",
        json={"content": "IP address matched known TOR exit node", "is_internal": True},
        headers=_bearer(token),
    )
    assert note_res.status_code == 201
    assert note_res.json()["content"] == "IP address matched known TOR exit node"

    notes_list = client.get(f"/api/v1/cases/{case_id}/notes", headers=_bearer(token)).json()
    assert len(notes_list) == 1

    # 2. Add Evidence
    ev_res = client.post(
        f"/api/v1/cases/{case_id}/evidence",
        json={
            "file_name": "affidavit_victim_statement.pdf",
            "file_url": "https://vault.fraudlens.internal/evidence/affidavit-001.pdf",
            "file_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "file_size_bytes": 1048576,
            "evidence_type": "AFFIDAVIT",
            "description": "Notarized victim identity theft statement",
        },
        headers=_bearer(token),
    )
    assert ev_res.status_code == 201
    ev_data = ev_res.json()
    assert ev_data["file_name"] == "affidavit_victim_statement.pdf"
    assert ev_data["file_hash"] == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

    evidence_list = client.get(f"/api/v1/cases/{case_id}/evidence", headers=_bearer(token)).json()
    assert len(evidence_list) == 1


def test_audit_logs_recorded_for_case_operations(client: TestClient, db: Session, case_test_env):
    token = case_test_env["token"]

    res = client.post(
        "/api/v1/cases/",
        json={"title": "Audited Case", "priority": "LOW"},
        headers=_bearer(token),
    )
    case_id = res.json()["id"]

    # Query audit logs from DB
    logs = db.query(AuditLog).filter_by(resource_type="CASE", resource_id=case_id).all()
    actions = [l.action for l in logs]
    assert "CASE_CREATED" in actions


# ─── Network Graph Intelligence Tests ────────────────────────────────────────

def test_subgraph_and_path_discovery(client: TestClient, db: Session, case_test_env):
    """
    Creates a multi-hop money laundering chain:
      Acc1 ---> (transfers $10,000) ---> Acc2 ---> (transfers $9,500) ---> Acc3 ---> (pays $9,000) ---> Merchant
    Tests:
      1. GET /graph/entity/ACCOUNT/{acc1.id} discovers all connected nodes & edges up to 3 hops
      2. GET /graph/trace traces the 3-hop path from Acc1 to Merchant
      3. GET /graph/metrics/ACCOUNT/{acc2.id} returns degree and volume metrics
    """
    token = case_test_env["token"]
    acc1 = case_test_env["acc1"]
    acc2 = case_test_env["acc2"]
    acc3 = case_test_env["acc3"]
    merchant = case_test_env["merchant"]

    # Build chain of graph edges in DB
    e1 = TransactionGraphEdge(
        source_entity_type="ACCOUNT",
        source_entity_id=acc1.id,
        target_entity_type="ACCOUNT",
        target_entity_id=acc2.id,
        edge_type="TRANSFERRED_TO",
        weight=Decimal("10000.00"),
    )
    e2 = TransactionGraphEdge(
        source_entity_type="ACCOUNT",
        source_entity_id=acc2.id,
        target_entity_type="ACCOUNT",
        target_entity_id=acc3.id,
        edge_type="TRANSFERRED_TO",
        weight=Decimal("9500.00"),
    )
    e3 = TransactionGraphEdge(
        source_entity_type="ACCOUNT",
        source_entity_id=acc3.id,
        target_entity_type="MERCHANT",
        target_entity_id=merchant.id,
        edge_type="PAID_TO",
        weight=Decimal("9000.00"),
    )
    db.add_all([e1, e2, e3])
    db.commit()

    # 1. Test Subgraph
    graph_res = client.get(
        f"/api/v1/graph/entity/ACCOUNT/{acc1.id}?max_hops=3", headers=_bearer(token)
    )
    assert graph_res.status_code == 200
    graph_data = graph_res.json()
    assert graph_data["root_node_id"] == str(acc1.id)
    node_ids = [n["id"] for n in graph_data["nodes"]]
    assert str(acc1.id) in node_ids
    assert str(acc2.id) in node_ids
    assert str(acc3.id) in node_ids
    assert str(merchant.id) in node_ids
    assert len(graph_data["edges"]) >= 3

    # Nodes have decorated labels
    acc1_node = next(n for n in graph_data["nodes"] if n["id"] == str(acc1.id))
    assert acc1.account_number in acc1_node["label"]
    merch_node = next(n for n in graph_data["nodes"] if n["id"] == str(merchant.id))
    assert merchant.merchant_name in merch_node["label"]

    # 2. Test Path Tracing
    trace_res = client.get(
        f"/api/v1/graph/trace?source_type=ACCOUNT&source_id={acc1.id}&target_type=MERCHANT&target_id={merchant.id}&max_depth=4",
        headers=_bearer(token),
    )
    assert trace_res.status_code == 200
    trace_data = trace_res.json()
    assert trace_data["paths_count"] >= 1
    path = trace_data["paths"][0]
    # Path has 3 hops: Acc1 -> Acc2 -> Acc3 -> Merchant
    assert len(path) == 3
    assert path[0]["source"]["id"] == str(acc1.id)
    assert path[0]["target"]["id"] == str(acc2.id)
    assert path[1]["source"]["id"] == str(acc2.id)
    assert path[1]["target"]["id"] == str(acc3.id)
    assert path[2]["source"]["id"] == str(acc3.id)
    assert path[2]["target"]["id"] == str(merchant.id)

    # 3. Test Entity Metrics on intermediary Acc2 (1 in edge $10,000, 1 out edge $9,500)
    metrics_res = client.get(
        f"/api/v1/graph/metrics/ACCOUNT/{acc2.id}", headers=_bearer(token)
    )
    assert metrics_res.status_code == 200
    metrics = metrics_res.json()
    assert metrics["in_degree"] == 1
    assert metrics["out_degree"] == 1
    assert metrics["total_degree"] == 2
    assert metrics["in_volume"] == 10000.00
    assert metrics["out_volume"] == 9500.00
    assert metrics["total_volume"] == 19500.00
