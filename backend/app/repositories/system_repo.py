from typing import Dict
from sqlalchemy.orm import Session
from sqlalchemy import text, func, select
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
)


class SystemRepository:
    TABLE_MAP = {
        "users": User,
        "audit_logs": AuditLog,
        "customers": Customer,
        "accounts": Account,
        "devices": Device,
        "merchants": Merchant,
        "transactions": Transaction,
        "transaction_graph_edges": TransactionGraphEdge,
        "fraud_rules": FraudRule,
        "fraud_alerts": FraudAlert,
        "cases": Case,
        "case_transactions": CaseTransaction,
        "case_notes": CaseNote,
        "case_evidence": CaseEvidence,
    }

    def get_table_counts(self, db: Session) -> Dict[str, int]:
        """
        Executes real count queries for all system tables.
        """
        counts = {}
        for table_name, model in self.TABLE_MAP.items():
            try:
                count = db.scalar(select(func.count()).select_from(model))
                counts[table_name] = count or 0
            except Exception:
                counts[table_name] = 0
        return counts


system_repo = SystemRepository()
