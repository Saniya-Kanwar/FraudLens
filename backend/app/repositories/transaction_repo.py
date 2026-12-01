"""
Repositories for Transaction and TransactionGraphEdge.
"""
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import select, func, and_
from sqlalchemy.orm import Session, selectinload

from app.models.transaction import Transaction, TransactionGraphEdge
from app.models.enums import TransactionStatus
from app.repositories.base import BaseRepository


class TransactionRepository(BaseRepository[Transaction]):
    def __init__(self):
        super().__init__(Transaction)

    def get_by_external_id(self, db: Session, external_tx_id: str) -> Optional[Transaction]:
        stmt = select(Transaction).where(Transaction.external_tx_id == external_tx_id)
        return db.scalars(stmt).first()

    def count_by_account_in_window(
        self,
        db: Session,
        account_id: str,
        window_seconds: int,
    ) -> int:
        """
        Velocity check: counts completed transactions from the given source account
        within the last `window_seconds` seconds. Used by the rule engine.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=window_seconds)
        stmt = (
            select(func.count())
            .select_from(Transaction)
            .where(
                and_(
                    Transaction.source_account_id == account_id,
                    Transaction.tx_timestamp >= cutoff,
                    Transaction.status == TransactionStatus.COMPLETED,
                )
            )
        )
        return db.scalar(stmt) or 0

    def get_last_by_account(
        self,
        db: Session,
        account_id: str,
        exclude_tx_id: Optional[str] = None,
    ) -> Optional[Transaction]:
        """
        Returns the most recent prior transaction from this source account
        (used for impossible-travel geo-velocity check).
        """
        stmt = (
            select(Transaction)
            .where(Transaction.source_account_id == account_id)
            .order_by(Transaction.tx_timestamp.desc())
        )
        if exclude_tx_id:
            stmt = stmt.where(Transaction.id != exclude_tx_id)
        stmt = stmt.limit(1)
        return db.scalars(stmt).first()

    def list_filtered(
        self,
        db: Session,
        account_id: Optional[str] = None,
        status: Optional[str] = None,
        min_risk_score: Optional[float] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[Transaction]:
        stmt = select(Transaction).options(selectinload(Transaction.alerts))
        if account_id:
            stmt = stmt.where(Transaction.source_account_id == account_id)
        if status:
            stmt = stmt.where(Transaction.status == status)
        if min_risk_score is not None:
            stmt = stmt.where(Transaction.ml_risk_score >= min_risk_score)
        stmt = stmt.order_by(Transaction.tx_timestamp.desc()).offset(skip).limit(limit)
        return list(db.scalars(stmt).all())

    def create_graph_edge(
        self,
        db: Session,
        source_type: str,
        source_id: uuid.UUID,
        target_type: str,
        target_id: uuid.UUID,
        edge_type: str,
        weight: Decimal,
        transaction_id: uuid.UUID,
    ) -> TransactionGraphEdge:
        edge = TransactionGraphEdge(
            source_entity_type=source_type,
            source_entity_id=source_id,
            target_entity_type=target_type,
            target_entity_id=target_id,
            edge_type=edge_type,
            weight=weight,
            transaction_id=transaction_id,
        )
        db.add(edge)
        # Flush but do not commit — called within the ingestion transaction
        db.flush()
        return edge


tx_repo = TransactionRepository()
transaction_repo = tx_repo
