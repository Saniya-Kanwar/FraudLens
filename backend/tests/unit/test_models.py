import uuid
from datetime import datetime, timezone
from decimal import Decimal
import pytest
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.models import (
    User,
    AuditLog,
    Customer,
    Account,
    Device,
    Merchant,
    Transaction,
    TransactionGraphEdge,
    FraudRule,
    FraudAlert,
    Case,
    CaseTransaction,
    CaseNote,
    CaseEvidence,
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
from app.core.security import get_password_hash, verify_password


def test_user_creation_and_password_hashing(db: Session):
    raw_password = "SecurePassword123!"
    user = User(
        email="analyst@fraudlens.internal",
        password_hash=get_password_hash(raw_password),
        full_name="Sarah Investigator",
        role=UserRole.SENIOR_INVESTIGATOR,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    assert user.id is not None
    assert user.email == "analyst@fraudlens.internal"
    assert user.role == UserRole.SENIOR_INVESTIGATOR
    assert verify_password(raw_password, user.password_hash) is True
    assert verify_password("WrongPassword!", user.password_hash) is False


def test_customer_and_account_relationships(db: Session):
    customer = Customer(
        external_customer_id="CUST-10001",
        first_name="Jane",
        last_name="Doe",
        email="jane.doe@example.com",
        phone="+15551234567",
        kyc_status=KYCStatus.VERIFIED,
        baseline_risk_score=Decimal("0.1200"),
        customer_metadata={"vip": False, "channel_preference": "mobile"},
    )
    db.add(customer)
    db.flush()

    account1 = Account(
        customer_id=customer.id,
        account_number="ACC-998877",
        account_type=AccountType.CHECKING,
        currency="USD",
        balance=Decimal("15450.50"),
        status=AccountStatus.ACTIVE,
    )
    account2 = Account(
        customer_id=customer.id,
        account_number="ACC-998878",
        account_type=AccountType.SAVINGS,
        currency="USD",
        balance=Decimal("50000.00"),
        status=AccountStatus.ACTIVE,
    )
    db.add_all([account1, account2])
    db.commit()
    db.refresh(customer)

    assert len(customer.accounts) == 2
    account_numbers = [acc.account_number for acc in customer.accounts]
    assert "ACC-998877" in account_numbers
    assert "ACC-998878" in account_numbers


def test_transaction_lifecycle_and_fraud_alert(db: Session):
    # Setup customer, account, merchant
    customer = Customer(
        external_customer_id=f"CUST-{uuid.uuid4().hex[:6]}",
        first_name="Alice",
        last_name="Smith",
    )
    db.add(customer)
    db.flush()

    account = Account(
        customer_id=customer.id,
        account_number=f"ACC-{uuid.uuid4().hex[:8]}",
        balance=Decimal("5000.00"),
    )
    merchant = Merchant(
        merchant_name="Electronics Hub",
        merchant_category_code="5732",
        country_code="USA",
        risk_level=RiskLevel.MEDIUM,
    )
    db.add_all([account, merchant])
    db.flush()

    # Create high-risk transaction
    tx = Transaction(
        external_tx_id=f"TX-{uuid.uuid4().hex[:12]}",
        source_account_id=account.id,
        merchant_id=merchant.id,
        amount=Decimal("4500.00"),
        currency="USD",
        tx_type=TransactionType.PAYMENT,
        channel=TransactionChannel.WEB,
        status=TransactionStatus.COMPLETED,
        ml_risk_score=Decimal("0.8950"),
        raw_payload={"ip": "198.51.100.24", "user_agent": "Mozilla/5.0"},
        tx_timestamp=datetime.now(timezone.utc),
    )
    db.add(tx)
    db.flush()

    # Rule & Alert
    rule = FraudRule(
        rule_code=f"RULE-{uuid.uuid4().hex[:6]}",
        name="Large Purchase Spike",
        severity=RuleSeverity.HIGH,
        condition_logic={"threshold": 4000.0},
    )
    db.add(rule)
    db.flush()

    alert = FraudAlert(
        transaction_id=tx.id,
        rule_id=rule.id,
        alert_title="Large Electronic Store Spend",
        severity=RuleSeverity.HIGH,
        risk_score=Decimal("0.8950"),
        status=AlertStatus.NEW,
        context_data={"triggered_amount": 4500.00},
    )
    db.add(alert)
    db.commit()

    db.refresh(tx)
    assert len(tx.alerts) == 1
    assert tx.alerts[0].alert_title == "Large Electronic Store Spend"
    assert tx.alerts[0].severity == RuleSeverity.HIGH


def test_case_management_and_evidence(db: Session):
    investigator = User(
        email=f"lead-{uuid.uuid4().hex[:4]}@fraudlens.internal",
        password_hash=get_password_hash("LeadPass123!"),
        full_name="Lead Investigator",
        role=UserRole.SENIOR_INVESTIGATOR,
    )
    db.add(investigator)
    db.flush()

    case = Case(
        case_number=f"CASE-2026-{uuid.uuid4().hex[:6].upper()}",
        title="Suspected Account Takeover Ring",
        description="Multiple high-value transfers originating from new device fingerprint.",
        priority=CasePriority.URGENT,
        status=CaseStatus.UNDER_INVESTIGATION,
        assigned_to_user_id=investigator.id,
        created_by_user_id=investigator.id,
        total_fraud_amount=Decimal("12500.00"),
    )
    db.add(case)
    db.flush()

    # Add Note
    note = CaseNote(
        case_id=case.id,
        author_id=investigator.id,
        content="Contacted cardholder to verify IP location.",
        is_internal=True,
    )
    # Add Evidence
    evidence = CaseEvidence(
        case_id=case.id,
        uploaded_by=investigator.id,
        file_name="suspicious_login_session.pcap",
        file_url="https://storage.fraudlens.internal/cases/evidence-001.pcap",
        file_hash="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        file_size_bytes=2048576,
        evidence_type="NETWORK_CAPTURE",
        description="Packet capture of the login transaction session",
    )
    db.add_all([note, evidence])
    db.commit()

    db.refresh(case)
    assert len(case.notes) == 1
    assert len(case.evidence) == 1
    assert case.notes[0].content == "Contacted cardholder to verify IP location."
    assert case.evidence[0].file_size_bytes == 2048576


def test_transaction_graph_edge(db: Session):
    source_acc_id = uuid.uuid4()
    target_acc_id = uuid.uuid4()

    edge = TransactionGraphEdge(
        source_entity_type="ACCOUNT",
        source_entity_id=source_acc_id,
        target_entity_type="ACCOUNT",
        target_entity_id=target_acc_id,
        edge_type="TRANSFERRED_TO",
        weight=Decimal("5000.00"),
    )
    db.add(edge)
    db.commit()
    db.refresh(edge)

    assert edge.id is not None
    assert edge.edge_type == "TRANSFERRED_TO"
    assert edge.weight == Decimal("5000.00")


def test_transaction_rollback_consistency(db: Session):
    """
    Verifies ACID transaction consistency:
    If a database constraint violation occurs, the session rolls back
    without leaving corrupt partial data.
    """
    unique_email = f"user-{uuid.uuid4().hex[:6]}@fraudlens.internal"
    user1 = User(
        email=unique_email,
        password_hash=get_password_hash("Pass12345!"),
        full_name="User One",
    )
    db.add(user1)
    db.commit()

    # Attempting to add duplicate email should raise IntegrityError
    user2 = User(
        email=unique_email,
        password_hash=get_password_hash("Pass12345!"),
        full_name="User Duplicate",
    )
    db.add(user2)
    with pytest.raises(IntegrityError):
        db.commit()

    db.rollback()

    # Clean state verified: only 1 user exists with that email
    existing = db.query(User).filter_by(email=unique_email).all()
    assert len(existing) == 1
