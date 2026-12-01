import os
import sys
import uuid
from decimal import Decimal
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Bootstrap sys.path
_root = Path(__file__).resolve().parent.parent.parent
_backend = _root / "backend"
for _d in [str(_backend), str(_root)]:
    if _d not in sys.path:
        sys.path.insert(0, _d)

dev_db_path = _root / "fraudlens_dev.db"
os.environ.setdefault("DATABASE_URL", f"sqlite:///{dev_db_path.as_posix()}")

from app.core.database import Base, engine, SessionLocal
import app.models  # Register all models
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
from app.models.user import User
from app.models.customer import Customer, Account, Device, Merchant
from app.models.rule import FraudRule, FraudAlert
from app.models.transaction import Transaction, TransactionGraphEdge
from app.models.case import Case, CaseNote, CaseEvidence, CaseTransaction
InvestigationCase = Case
from app.models.prediction import ModelPrediction
from app.core.security import get_password_hash
from ml.service import ml_service


def seed_database():
    print(f"Initializing database schema at: {os.environ['DATABASE_URL']}")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # 1. Seed Users
        admin_user = db.query(User).filter_by(email="admin@example.com").first()
        if not admin_user:
            admin_user = User(
                email="admin@example.com",
                password_hash=get_password_hash("Admin12345!"),
                full_name="Chief Investigator Admin",
                role=UserRole.ADMIN,
                is_active=True,
            )
            db.add(admin_user)

        analyst_user = db.query(User).filter_by(email="analyst@example.com").first()
        if not analyst_user:
            analyst_user = User(
                email="analyst@example.com",
                password_hash=get_password_hash("Analyst12345!"),
                full_name="Senior Fraud Analyst",
                role=UserRole.ANALYST,
                is_active=True,
            )
            db.add(analyst_user)

        db.commit()
        db.refresh(admin_user)
        db.refresh(analyst_user)
        print("Seeded Admin and Analyst users.")

        # 2. Seed Baseline Rules
        rules = [
            {
                "rule_code": "RULE-VEL-001",
                "name": "Rapid Transaction Velocity",
                "description": "More than 3 transactions from same account within 60 seconds",
                "severity": RuleSeverity.HIGH,
                "condition_logic": {"type": "velocity", "window_seconds": 60, "max_count": 3, "field": "source_account_id"},
            },
            {
                "rule_code": "RULE-AMT-001",
                "name": "High Value Transfer Threshold",
                "description": "Single transaction amount >= $10,000",
                "severity": RuleSeverity.MEDIUM,
                "condition_logic": {"type": "threshold", "field": "amount", "operator": ">=", "value": 10000.00},
            },
            {
                "rule_code": "RULE-GEO-001",
                "name": "Impossible Travel Velocity",
                "description": "Consecutive transactions speed > 900 km/h",
                "severity": RuleSeverity.CRITICAL,
                "condition_logic": {"type": "geo_velocity", "max_speed_kmh": 900.0},
            },
            {
                "rule_code": "RULE-DEV-001",
                "name": "Untrusted Device High Amount",
                "description": "Untrusted device with amount > $2,500",
                "severity": RuleSeverity.HIGH,
                "condition_logic": {
                    "type": "composite",
                    "conditions": [
                        {"field": "device.is_trusted", "operator": "==", "value": False},
                        {"field": "amount", "operator": ">", "value": 2500.00},
                    ],
                },
            },
        ]
        for r in rules:
            existing_rule = db.query(FraudRule).filter_by(rule_code=r["rule_code"]).first()
            if not existing_rule:
                db_rule = FraudRule(
                    rule_code=r["rule_code"],
                    name=r["name"],
                    description=r["description"],
                    severity=r["severity"],
                    condition_logic=r["condition_logic"],
                    is_active=True,
                    created_by=admin_user.id,
                )
                db.add(db_rule)
        db.commit()
        print("Seeded standard baseline rules.")

        # 3. Seed Customers & Accounts & Devices
        cust1 = db.query(Customer).filter_by(external_customer_id="CUST-883921").first()
        if not cust1:
            cust1 = Customer(
                external_customer_id="CUST-883921",
                first_name="Alex",
                last_name="Vance",
                email="alex.vance@blackmesa.org",
                kyc_status=KYCStatus.VERIFIED,
            )
            db.add(cust1)
            db.commit()
            db.refresh(cust1)

        cust2 = db.query(Customer).filter_by(external_customer_id="CUST-442190").first()
        if not cust2:
            cust2 = Customer(
                external_customer_id="CUST-442190",
                first_name="Arthur",
                last_name="Dent",
                email="arthur.dent@galaxy.org",
                kyc_status=KYCStatus.VERIFIED,
            )
            db.add(cust2)
            db.commit()
            db.refresh(cust2)

        # Accounts
        acc1 = db.query(Account).filter_by(account_number="ACC-CHK-9910").first()
        if not acc1:
            acc1 = Account(
                customer_id=cust1.id,
                account_number="ACC-CHK-9910",
                account_type=AccountType.CHECKING,
                currency="USD",
                balance=Decimal("185420.50"),
                status=AccountStatus.ACTIVE,
            )
            db.add(acc1)

        acc2 = db.query(Account).filter_by(account_number="ACC-SAV-3321").first()
        if not acc2:
            acc2 = Account(
                customer_id=cust2.id,
                account_number="ACC-SAV-3321",
                account_type=AccountType.SAVINGS,
                currency="USD",
                balance=Decimal("45200.00"),
                status=AccountStatus.ACTIVE,
            )
            db.add(acc2)

        acc3 = db.query(Account).filter_by(account_number="ACC-MULE-7701").first()
        if not acc3:
            acc3 = Account(
                customer_id=cust2.id,
                account_number="ACC-MULE-7701",
                account_type=AccountType.CHECKING,
                currency="USD",
                balance=Decimal("9400.00"),
                status=AccountStatus.ACTIVE,
            )
            db.add(acc3)

        # Device
        dev1 = db.query(Device).filter_by(device_fingerprint="fp-mac-m2-8821").first()
        if not dev1:
            dev1 = Device(
                customer_id=cust1.id,
                device_fingerprint="fp-mac-m2-8821",
                device_type="Desktop",
                os="macOS 14.4",
                browser="Chrome 122",
                ip_address="198.51.100.42",
                is_trusted=True,
            )
            db.add(dev1)

        dev2 = db.query(Device).filter_by(device_fingerprint="fp-android-mule-09").first()
        if not dev2:
            dev2 = Device(
                customer_id=cust2.id,
                device_fingerprint="fp-android-mule-09",
                device_type="Mobile",
                os="Android 14",
                browser="Mobile Safari",
                ip_address="203.0.113.88",
                is_trusted=False,
            )
            db.add(dev2)

        db.commit()
        db.refresh(acc1)
        db.refresh(acc2)
        db.refresh(acc3)
        db.refresh(dev1)
        db.refresh(dev2)
        print("Seeded Customers, Accounts, and Devices.")

        # 4. Seed Transactions
        now = datetime.now(timezone.utc)
        sample_txs = [
            {
                "ref": "TX-WEB-00104",
                "src": acc1.id,
                "dst": acc2.id,
                "dev": dev1.id,
                "amount": Decimal("245.50"),
                "channel": TransactionChannel.WEB,
                "type": TransactionType.TRANSFER,
                "status": TransactionStatus.COMPLETED,
                "time": now - timedelta(hours=6),
            },
            {
                "ref": "TX-API-00215",
                "src": acc1.id,
                "dst": acc2.id,
                "dev": dev1.id,
                "amount": Decimal("180.00"),
                "channel": TransactionChannel.API,
                "type": TransactionType.PAYMENT,
                "status": TransactionStatus.COMPLETED,
                "time": now - timedelta(hours=4),
            },
            {
                "ref": "TX-MOB-00388",
                "src": acc2.id,
                "dst": acc3.id,
                "dev": dev2.id,
                "amount": Decimal("15500.00"),  # High value threshold trigger!
                "channel": TransactionChannel.MOBILE_APP,
                "type": TransactionType.TRANSFER,
                "status": TransactionStatus.COMPLETED,
                "time": now - timedelta(hours=2),
            },
            {
                "ref": "TX-API-00499",
                "src": acc3.id,
                "dst": acc1.id,
                "dev": dev2.id,
                "amount": Decimal("48500.00"),  # Severe anomaly spike!
                "channel": TransactionChannel.API,
                "type": TransactionType.TRANSFER,
                "status": TransactionStatus.PENDING,
                "time": now - timedelta(minutes=45),
            },
        ]

        created_tx_objects = []
        for stx in sample_txs:
            existing_tx = db.query(Transaction).filter_by(external_tx_id=stx["ref"]).first()
            if not existing_tx:
                tx_obj = Transaction(
                    external_tx_id=stx["ref"],
                    source_account_id=stx["src"],
                    destination_account_id=stx["dst"],
                    device_id=stx["dev"],
                    amount=stx["amount"],
                    currency="USD",
                    tx_type=stx["type"],
                    channel=stx["channel"],
                    status=stx["status"],
                    tx_timestamp=stx["time"],
                )
                db.add(tx_obj)
                db.flush()
                created_tx_objects.append(tx_obj)
            else:
                created_tx_objects.append(existing_tx)

        db.commit()
        for t in created_tx_objects:
            db.refresh(t)

        # 5. Graph edges
        for t in created_tx_objects:
            if t.source_account_id and t.destination_account_id:
                edge = db.query(TransactionGraphEdge).filter_by(transaction_id=t.id).first()
                if not edge:
                    edge = TransactionGraphEdge(
                        source_entity_type="ACCOUNT",
                        source_entity_id=t.source_account_id,
                        target_entity_type="ACCOUNT",
                        target_entity_id=t.destination_account_id,
                        edge_type="TRANSFERRED_TO",
                        weight=t.amount,
                        transaction_id=t.id,
                    )
                    db.add(edge)
        db.commit()

        # 6. ML Predictions & Score updates
        for t in created_tx_objects:
            try:
                pred = ml_service.predict_transaction(db, t.id, persist=True)
                t.ml_risk_score = Decimal(str(pred["anomaly_score"]))
            except Exception as e:
                pass
        db.commit()
        print("Computed ML anomaly scores and materialized graph edges.")

        # 7. Seed Fraud Alert
        high_tx = next((t for t in created_tx_objects if t.amount >= 10000), created_tx_objects[0])
        existing_alert = db.query(FraudAlert).filter_by(transaction_id=high_tx.id).first()
        if not existing_alert:
            alert = FraudAlert(
                transaction_id=high_tx.id,
                alert_title="High Value Transfer Threshold Exceeded",
                severity=RuleSeverity.CRITICAL if high_tx.amount > 20000 else RuleSeverity.HIGH,
                risk_score=0.88,
                status=AlertStatus.NEW,
                context_data={
                    "rule_code": "RULE-AMT-001",
                    "amount": float(high_tx.amount),
                    "threshold": 10000.00,
                    "account": str(high_tx.source_account_id),
                },
            )
            db.add(alert)
            db.commit()
            db.refresh(alert)
            print("Seeded active fraud alert.")
        else:
            alert = existing_alert

        # 8. Seed Case Dossier
        existing_case = db.query(InvestigationCase).filter_by(case_number="CASE-2026-001").first()
        if not existing_case:
            inv_case = InvestigationCase(
                case_number="CASE-2026-001",
                title="Rapid Multi-Account Mule Disbursement Ring",
                description="High velocity disbursements detected from untrusted mobile device across multiple accounts.",
                status=CaseStatus.UNDER_INVESTIGATION,
                priority=CasePriority.URGENT,
                created_by_user_id=admin_user.id,
                assigned_to_user_id=analyst_user.id,
                total_fraud_amount=Decimal("64000.00"),
            )
            db.add(inv_case)
            db.commit()
            db.refresh(inv_case)

            # Link alert to case
            alert.case_id = inv_case.id

            # Add Note
            note = CaseNote(
                case_id=inv_case.id,
                author_id=analyst_user.id,
                content="Initial forensic assessment: source account transacted via untrusted Android device (fp-android-mule-09). Initiated KYC re-verification.",
                is_internal=True,
            )
            db.add(note)

            # Add Evidence with SHA-256
            evidence = CaseEvidence(
                case_id=inv_case.id,
                uploaded_by=analyst_user.id,
                file_name="mule_network_device_logs.pcap",
                file_url="https://secure-evidence.fraudlens.internal/cases/2026-001/mule_network_device_logs.pcap",
                file_hash="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
                file_size_bytes=1048576,
                evidence_type="NETWORK_PCAP",
                description="Packet capture of API transactions routed via anonymous proxy.",
            )
            db.add(evidence)

            # Attach Transaction
            case_tx = CaseTransaction(
                case_id=inv_case.id,
                transaction_id=high_tx.id,
                added_by=analyst_user.id,
                notes="Primary disbursement transaction triggering threshold alert.",
            )
            db.add(case_tx)
            db.commit()
            print("Seeded Investigation Case dossier with notes, cryptographic evidence, and alert link.")

        print("Seeding complete successfully!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
