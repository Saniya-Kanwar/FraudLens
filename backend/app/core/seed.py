import uuid
from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.user import User
from app.models.customer import Customer, Account, Device, Merchant
from app.models.rule import FraudRule
from app.models.enums import (
    UserRole,
    KYCStatus,
    AccountType,
    AccountStatus,
    RiskLevel,
    RuleSeverity,
)


def seed_database(db: Session = None):
    close_session = False
    if db is None:
        db = SessionLocal()
        close_session = True

    try:
        print("[FraudLens Seed] Seeding default users...")
        users_data = [
            (
                "admin@fraudlens.internal",
                "Admin@FraudLens2026!",
                "System Administrator",
                UserRole.ADMIN,
            ),
            (
                "investigator@fraudlens.internal",
                "Investigator2026!",
                "Senior Fraud Investigator",
                UserRole.SENIOR_INVESTIGATOR,
            ),
            (
                "analyst@fraudlens.internal",
                "Analyst2026!",
                "Fraud Risk Analyst",
                UserRole.ANALYST,
            ),
            (
                "auditor@fraudlens.internal",
                "Auditor2026!",
                "Compliance & Audit Officer",
                UserRole.AUDITOR,
            ),
        ]

        created_users = {}
        for email, password, name, role in users_data:
            existing = db.query(User).filter_by(email=email).first()
            if not existing:
                u = User(
                    id=uuid.uuid4(),
                    email=email,
                    password_hash=get_password_hash(password),
                    full_name=name,
                    role=role,
                    is_active=True,
                )
                db.add(u)
                db.flush()
                created_users[role] = u
                print(f"  + Created user: {email} ({role.value})")
            else:
                created_users[role] = existing

        admin_user = created_users.get(UserRole.ADMIN)

        print("[FraudLens Seed] Seeding baseline detection rules...")
        rules_data = [
            {
                "rule_code": "RULE-VEL-001",
                "name": "Rapid Transaction Velocity",
                "description": "Triggers when more than 3 transactions occur from the same account within 60 seconds.",
                "severity": RuleSeverity.HIGH,
                "condition_logic": {
                    "type": "velocity",
                    "window_seconds": 60,
                    "max_count": 3,
                    "field": "source_account_id",
                },
            },
            {
                "rule_code": "RULE-AMT-001",
                "name": "High Value Transfer Threshold",
                "description": "Triggers on single transaction amounts exceeding $10,000 for Currency Transaction Report (CTR) compliance review.",
                "severity": RuleSeverity.MEDIUM,
                "condition_logic": {
                    "type": "threshold",
                    "field": "amount",
                    "operator": ">=",
                    "value": 10000.00,
                },
            },
            {
                "rule_code": "RULE-GEO-001",
                "name": "Impossible Travel Velocity",
                "description": "Triggers when two consecutive transactions originate from locations further apart than physically possible (speed > 900 km/h).",
                "severity": RuleSeverity.CRITICAL,
                "condition_logic": {
                    "type": "geo_velocity",
                    "max_speed_kmh": 900.0,
                },
            },
            {
                "rule_code": "RULE-DEV-001",
                "name": "Unrecognized Untrusted Device with High Amount",
                "description": "Triggers when an untrusted or new device performs a transaction over $2,500.",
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

        for r in rules_data:
            existing_rule = db.query(FraudRule).filter_by(rule_code=r["rule_code"]).first()
            if not existing_rule:
                rule = FraudRule(
                    id=uuid.uuid4(),
                    rule_code=r["rule_code"],
                    name=r["name"],
                    description=r["description"],
                    severity=r["severity"],
                    condition_logic=r["condition_logic"],
                    is_active=True,
                    created_by=admin_user.id if admin_user else None,
                )
                db.add(rule)
                print(f"  + Created rule: {r['rule_code']} ({r['name']})")

        print("[FraudLens Seed] Seeding sample banking counterparties...")
        merchants_data = [
            ("Apex Electronics Hub", "5732", "USA", RiskLevel.MEDIUM),
            ("Global Luxury Jewelers", "5094", "USA", RiskLevel.HIGH),
            ("QuickMart Daily Grocery", "5411", "USA", RiskLevel.LOW),
            ("Offshore Crypto Liquidity", "6051", "CYM", RiskLevel.CRITICAL),
        ]
        for name, mcc, country, risk in merchants_data:
            existing_m = db.query(Merchant).filter_by(merchant_name=name).first()
            if not existing_m:
                m = Merchant(
                    id=uuid.uuid4(),
                    merchant_name=name,
                    merchant_category_code=mcc,
                    country_code=country,
                    risk_level=risk,
                )
                db.add(m)
                print(f"  + Created merchant: {name} (MCC {mcc})")

        db.commit()
        print("[FraudLens Seed] Database seeding completed successfully!")
    except Exception as exc:
        db.rollback()
        print(f"[FraudLens Seed ERROR] Seeding failed: {exc}")
        raise exc
    finally:
        if close_session:
            db.close()


if __name__ == "__main__":
    seed_database()
