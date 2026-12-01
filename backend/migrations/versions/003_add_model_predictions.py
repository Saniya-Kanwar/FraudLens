"""Add model_predictions table

Revision ID: 003_add_model_predictions
Revises: 002_add_refresh_tokens
Create Date: 2026-11-21 13:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "003_add_model_predictions"
down_revision: Union[str, None] = "002_add_refresh_tokens"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "model_predictions",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("transaction_id", sa.CHAR(36), sa.ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("model_version", sa.String(50), nullable=False),
        sa.Column("anomaly_score", sa.Numeric(5, 4), nullable=False),
        sa.Column("is_anomaly", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("risk_category", sa.String(20), nullable=False, server_default="LOW"),
        sa.Column("feature_snapshot", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("prediction_timestamp", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("transaction_id", "model_version", name="uq_tx_model_version"),
    )
    op.create_index("idx_predictions_tx_id", "model_predictions", ["transaction_id"])
    op.create_index("idx_predictions_model_version", "model_predictions", ["model_version"])
    op.create_index("idx_predictions_score", "model_predictions", ["anomaly_score"])
    op.create_index("idx_predictions_risk_category", "model_predictions", ["risk_category"])
    op.create_index("idx_predictions_timestamp", "model_predictions", ["prediction_timestamp"])


def downgrade() -> None:
    op.drop_table("model_predictions")
