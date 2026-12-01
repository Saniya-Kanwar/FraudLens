"""Initial schema migration

Revision ID: 001_initial_schema
Revises: None
Create Date: 2026-11-19 14:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Users
    op.create_table(
        "users",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column(
            "role",
            sa.Enum("ADMIN", "SENIOR_INVESTIGATOR", "ANALYST", "AUDITOR", name="user_role"),
            nullable=False,
            server_default="ANALYST",
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_users_email", "users", ["email"])

    # 2. Audit Logs
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("user_id", sa.CHAR(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(100), nullable=False),
        sa.Column("resource_id", sa.String(100), nullable=True),
        sa.Column("details", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_audit_logs_user_id", "audit_logs", ["user_id"])
    op.create_index("idx_audit_logs_action", "audit_logs", ["action"])
    op.create_index("idx_audit_logs_resource", "audit_logs", ["resource_type", "resource_id"])
    op.create_index("idx_audit_logs_created_at", "audit_logs", ["created_at"])

    # 3. Customers
    op.create_table(
        "customers",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("external_customer_id", sa.String(100), nullable=False, unique=True),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=False),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("phone", sa.String(50), nullable=True),
        sa.Column(
            "kyc_status",
            sa.Enum("UNVERIFIED", "PENDING", "VERIFIED", "REJECTED", name="kyc_status"),
            nullable=False,
            server_default="PENDING",
        ),
        sa.Column("baseline_risk_score", sa.Numeric(5, 4), server_default="0.0000", nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_customers_external_id", "customers", ["external_customer_id"])
    op.create_index("idx_customers_kyc_status", "customers", ["kyc_status"])
    op.create_index("idx_customers_risk_score", "customers", ["baseline_risk_score"])

    # 4. Accounts
    op.create_table(
        "accounts",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("customer_id", sa.CHAR(36), sa.ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("account_number", sa.String(64), nullable=False, unique=True),
        sa.Column(
            "account_type",
            sa.Enum("CHECKING", "SAVINGS", "CREDIT_CARD", "CRYPTO_WALLET", "LOAN", name="account_type"),
            nullable=False,
            server_default="CHECKING",
        ),
        sa.Column("currency", sa.String(3), nullable=False, server_default="USD"),
        sa.Column("balance", sa.Numeric(15, 2), nullable=False, server_default="0.00"),
        sa.Column(
            "status",
            sa.Enum("ACTIVE", "FROZEN", "SUSPENDED", "CLOSED", name="account_status"),
            nullable=False,
            server_default="ACTIVE",
        ),
        sa.Column("opened_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_accounts_customer_id", "accounts", ["customer_id"])
    op.create_index("idx_accounts_status", "accounts", ["status"])
    op.create_index("idx_accounts_account_number", "accounts", ["account_number"])

    # 5. Devices
    op.create_table(
        "devices",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("customer_id", sa.CHAR(36), sa.ForeignKey("customers.id", ondelete="SET NULL"), nullable=True),
        sa.Column("device_fingerprint", sa.String(255), nullable=False, unique=True),
        sa.Column("device_type", sa.String(50), nullable=True),
        sa.Column("os", sa.String(50), nullable=True),
        sa.Column("browser", sa.String(50), nullable=True),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("is_trusted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_devices_customer_id", "devices", ["customer_id"])
    op.create_index("idx_devices_fingerprint", "devices", ["device_fingerprint"])
    op.create_index("idx_devices_ip_address", "devices", ["ip_address"])

    # 6. Merchants
    op.create_table(
        "merchants",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("merchant_name", sa.String(200), nullable=False),
        sa.Column("merchant_category_code", sa.String(10), nullable=False),
        sa.Column("country_code", sa.String(3), nullable=False, server_default="USA"),
        sa.Column(
            "risk_level",
            sa.Enum("LOW", "MEDIUM", "HIGH", "CRITICAL", name="risk_level"),
            nullable=False,
            server_default="LOW",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_merchants_mcc", "merchants", ["merchant_category_code"])
    op.create_index("idx_merchants_risk_level", "merchants", ["risk_level"])

    # 7. Transactions
    op.create_table(
        "transactions",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("external_tx_id", sa.String(100), nullable=False, unique=True),
        sa.Column("source_account_id", sa.CHAR(36), sa.ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("destination_account_id", sa.CHAR(36), sa.ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("merchant_id", sa.CHAR(36), sa.ForeignKey("merchants.id", ondelete="SET NULL"), nullable=True),
        sa.Column("device_id", sa.CHAR(36), sa.ForeignKey("devices.id", ondelete="SET NULL"), nullable=True),
        sa.Column("amount", sa.Numeric(15, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="USD"),
        sa.Column(
            "tx_type",
            sa.Enum("DEPOSIT", "WITHDRAWAL", "TRANSFER", "PAYMENT", "REFUND", name="transaction_type"),
            nullable=False,
        ),
        sa.Column(
            "channel",
            sa.Enum("WEB", "MOBILE_APP", "POS_TERMINAL", "ATM", "WIRE_TRANSFER", "API", name="transaction_channel"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum("PENDING", "COMPLETED", "DECLINED", "FLAGGED_BLOCKED", name="transaction_status"),
            nullable=False,
            server_default="COMPLETED",
        ),
        sa.Column("ml_risk_score", sa.Numeric(5, 4), server_default="0.0000", nullable=False),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("raw_payload", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("tx_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_transactions_source", "transactions", ["source_account_id", "tx_timestamp"])
    op.create_index("idx_transactions_dest", "transactions", ["destination_account_id", "tx_timestamp"])
    op.create_index("idx_transactions_merchant", "transactions", ["merchant_id"])
    op.create_index("idx_transactions_device", "transactions", ["device_id"])
    op.create_index("idx_transactions_ml_risk_score", "transactions", ["ml_risk_score"])
    op.create_index("idx_transactions_status", "transactions", ["status"])
    op.create_index("idx_transactions_timestamp", "transactions", ["tx_timestamp"])

    # 8. Fraud Rules
    op.create_table(
        "fraud_rules",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("rule_code", sa.String(50), nullable=False, unique=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "severity",
            sa.Enum("LOW", "MEDIUM", "HIGH", "CRITICAL", name="rule_severity"),
            nullable=False,
            server_default="MEDIUM",
        ),
        sa.Column("condition_logic", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_by", sa.CHAR(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_fraud_rules_active", "fraud_rules", ["is_active"])
    op.create_index("idx_fraud_rules_code", "fraud_rules", ["rule_code"])

    # 9. Cases
    op.create_table(
        "cases",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("case_number", sa.String(50), nullable=False, unique=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "priority",
            sa.Enum("LOW", "MEDIUM", "HIGH", "URGENT", name="case_priority"),
            nullable=False,
            server_default="MEDIUM",
        ),
        sa.Column(
            "status",
            sa.Enum("NEW", "ASSIGNED", "UNDER_INVESTIGATION", "PENDING_REVIEW", "RESOLVED_CONFIRMED_FRAUD", "RESOLVED_FALSE_POSITIVE", "CLOSED", name="case_status"),
            nullable=False,
            server_default="NEW",
        ),
        sa.Column("assigned_to_user_id", sa.CHAR(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_by_user_id", sa.CHAR(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("total_fraud_amount", sa.Numeric(15, 2), server_default="0.00", nullable=False),
        sa.Column("closed_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("idx_cases_number", "cases", ["case_number"])
    op.create_index("idx_cases_status", "cases", ["status"])
    op.create_index("idx_cases_priority", "cases", ["priority"])
    op.create_index("idx_cases_assigned_user", "cases", ["assigned_to_user_id"])
    op.create_index("idx_cases_created_at", "cases", ["created_at"])

    # 10. Fraud Alerts
    op.create_table(
        "fraud_alerts",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("transaction_id", sa.CHAR(36), sa.ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rule_id", sa.CHAR(36), sa.ForeignKey("fraud_rules.id", ondelete="SET NULL"), nullable=True),
        sa.Column("case_id", sa.CHAR(36), sa.ForeignKey("cases.id", ondelete="SET NULL"), nullable=True),
        sa.Column("alert_title", sa.String(255), nullable=False),
        sa.Column(
            "severity",
            sa.Enum("LOW", "MEDIUM", "HIGH", "CRITICAL", name="rule_severity"),
            nullable=False,
            server_default="MEDIUM",
        ),
        sa.Column("risk_score", sa.Numeric(5, 4), server_default="0.0000", nullable=False),
        sa.Column(
            "status",
            sa.Enum("NEW", "IN_TRIAGE", "ESCALATED_TO_CASE", "DISMISSED_FALSE_POSITIVE", "RESOLVED", name="alert_status"),
            nullable=False,
            server_default="NEW",
        ),
        sa.Column("context_data", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("idx_fraud_alerts_tx", "fraud_alerts", ["transaction_id"])
    op.create_index("idx_fraud_alerts_rule", "fraud_alerts", ["rule_id"])
    op.create_index("idx_fraud_alerts_case", "fraud_alerts", ["case_id"])
    op.create_index("idx_fraud_alerts_status", "fraud_alerts", ["status"])
    op.create_index("idx_fraud_alerts_severity", "fraud_alerts", ["severity"])
    op.create_index("idx_fraud_alerts_created_at", "fraud_alerts", ["created_at"])

    # 11. Case Transactions
    op.create_table(
        "case_transactions",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("case_id", sa.CHAR(36), sa.ForeignKey("cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("transaction_id", sa.CHAR(36), sa.ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("added_by", sa.CHAR(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("added_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("case_id", "transaction_id", name="uq_case_transaction"),
    )
    op.create_index("idx_case_transactions_case", "case_transactions", ["case_id"])
    op.create_index("idx_case_transactions_tx", "case_transactions", ["transaction_id"])

    # 12. Case Notes
    op.create_table(
        "case_notes",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("case_id", sa.CHAR(36), sa.ForeignKey("cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("author_id", sa.CHAR(36), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("is_internal", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_case_notes_case", "case_notes", ["case_id"])
    op.create_index("idx_case_notes_author", "case_notes", ["author_id"])

    # 13. Case Evidence
    op.create_table(
        "case_evidence",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("case_id", sa.CHAR(36), sa.ForeignKey("cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("uploaded_by", sa.CHAR(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_url", sa.String(1000), nullable=False),
        sa.Column("file_hash", sa.String(64), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("evidence_type", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_case_evidence_case", "case_evidence", ["case_id"])
    op.create_index("idx_case_evidence_hash", "case_evidence", ["file_hash"])

    # 14. Transaction Graph Edges
    op.create_table(
        "transaction_graph_edges",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("source_entity_type", sa.String(50), nullable=False),
        sa.Column("source_entity_id", sa.CHAR(36), nullable=False),
        sa.Column("target_entity_type", sa.String(50), nullable=False),
        sa.Column("target_entity_id", sa.CHAR(36), nullable=False),
        sa.Column("edge_type", sa.String(50), nullable=False),
        sa.Column("weight", sa.Numeric(15, 2), nullable=False, server_default="1.00"),
        sa.Column("transaction_id", sa.CHAR(36), sa.ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_graph_edges_source", "transaction_graph_edges", ["source_entity_type", "source_entity_id"])
    op.create_index("idx_graph_edges_target", "transaction_graph_edges", ["target_entity_type", "target_entity_id"])
    op.create_index("idx_graph_edges_type", "transaction_graph_edges", ["edge_type"])
    op.create_index("idx_graph_edges_tx", "transaction_graph_edges", ["transaction_id"])


def downgrade() -> None:
    op.drop_table("transaction_graph_edges")
    op.drop_table("case_evidence")
    op.drop_table("case_notes")
    op.drop_table("case_transactions")
    op.drop_table("fraud_alerts")
    op.drop_table("cases")
    op.drop_table("fraud_rules")
    op.drop_table("transactions")
    op.drop_table("merchants")
    op.drop_table("devices")
    op.drop_table("accounts")
    op.drop_table("customers")
    op.drop_table("audit_logs")
    op.drop_table("users")
