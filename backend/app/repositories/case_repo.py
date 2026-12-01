import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import select, func, and_
from sqlalchemy.orm import Session

from app.models.case import Case, CaseTransaction, CaseNote, CaseEvidence
from app.models.transaction import Transaction
from app.models.rule import FraudAlert
from app.models.enums import CasePriority, CaseStatus
from app.repositories.base import BaseRepository


class CaseRepository(BaseRepository[Case]):
    def __init__(self):
        super().__init__(Case)

    def create_case(
        self,
        db: Session,
        title: str,
        description: Optional[str],
        priority: CasePriority,
        created_by_user_id: uuid.UUID,
        case_number: Optional[str] = None,
        assigned_to_user_id: Optional[uuid.UUID] = None,
    ) -> Case:
        if not case_number:
            year = datetime.now(timezone.utc).year
            case_number = f"CASE-{year}-{uuid.uuid4().hex[:6].upper()}"

        case = Case(
            id=uuid.uuid4(),
            case_number=case_number,
            title=title,
            description=description,
            priority=priority,
            status=CaseStatus.NEW,
            assigned_to_user_id=assigned_to_user_id,
            created_by_user_id=created_by_user_id,
            total_fraud_amount=Decimal("0.00"),
        )
        db.add(case)
        db.flush()
        return case

    def get_by_case_number(self, db: Session, case_number: str) -> Optional[Case]:
        stmt = select(Case).where(Case.case_number == case_number)
        return db.scalars(stmt).first()

    def list_filtered(
        self,
        db: Session,
        status: Optional[CaseStatus] = None,
        priority: Optional[CasePriority] = None,
        assigned_to_user_id: Optional[uuid.UUID] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[Case]:
        stmt = select(Case)
        if status:
            stmt = stmt.where(Case.status == status)
        if priority:
            stmt = stmt.where(Case.priority == priority)
        if assigned_to_user_id:
            stmt = stmt.where(Case.assigned_to_user_id == assigned_to_user_id)
        stmt = stmt.order_by(Case.created_at.desc()).offset(skip).limit(limit)
        return list(db.scalars(stmt).all())

    def recalculate_total_amount(self, db: Session, case_id: uuid.UUID) -> Decimal:
        """
        Sums up amounts of all transactions associated with this case.
        """
        stmt = (
            select(func.coalesce(func.sum(Transaction.amount), 0))
            .select_from(CaseTransaction)
            .join(Transaction, CaseTransaction.transaction_id == Transaction.id)
            .where(CaseTransaction.case_id == case_id)
        )
        total = db.scalar(stmt) or Decimal("0.00")
        case = self.get_by_id(db, case_id)
        if case:
            case.total_fraud_amount = total
            db.flush()
        return total

    def attach_transaction(
        self,
        db: Session,
        case_id: uuid.UUID,
        transaction_id: uuid.UUID,
        added_by: Optional[uuid.UUID] = None,
        notes: Optional[str] = None,
    ) -> CaseTransaction:
        case_tx = CaseTransaction(
            id=uuid.uuid4(),
            case_id=case_id,
            transaction_id=transaction_id,
            added_by=added_by,
            notes=notes,
        )
        db.add(case_tx)
        db.flush()
        self.recalculate_total_amount(db, case_id)
        return case_tx

    def detach_transaction(
        self, db: Session, case_id: uuid.UUID, transaction_id: uuid.UUID
    ) -> bool:
        stmt = select(CaseTransaction).where(
            CaseTransaction.case_id == case_id,
            CaseTransaction.transaction_id == transaction_id,
        )
        case_tx = db.scalars(stmt).first()
        if case_tx:
            db.delete(case_tx)
            db.flush()
            self.recalculate_total_amount(db, case_id)
            return True
        return False

    def add_note(
        self,
        db: Session,
        case_id: uuid.UUID,
        author_id: uuid.UUID,
        content: str,
        is_internal: bool = True,
    ) -> CaseNote:
        note = CaseNote(
            id=uuid.uuid4(),
            case_id=case_id,
            author_id=author_id,
            content=content,
            is_internal=is_internal,
        )
        db.add(note)
        db.flush()
        return note

    def list_notes(self, db: Session, case_id: uuid.UUID) -> List[CaseNote]:
        stmt = (
            select(CaseNote)
            .where(CaseNote.case_id == case_id)
            .order_by(CaseNote.created_at.asc())
        )
        return list(db.scalars(stmt).all())

    def add_evidence(
        self,
        db: Session,
        case_id: uuid.UUID,
        uploaded_by: Optional[uuid.UUID],
        file_name: str,
        file_url: str,
        file_hash: str,
        file_size_bytes: int,
        evidence_type: str,
        description: Optional[str] = None,
    ) -> CaseEvidence:
        evidence = CaseEvidence(
            id=uuid.uuid4(),
            case_id=case_id,
            uploaded_by=uploaded_by,
            file_name=file_name,
            file_url=file_url,
            file_hash=file_hash,
            file_size_bytes=file_size_bytes,
            evidence_type=evidence_type,
            description=description,
        )
        db.add(evidence)
        db.flush()
        return evidence

    def list_evidence(self, db: Session, case_id: uuid.UUID) -> List[CaseEvidence]:
        stmt = (
            select(CaseEvidence)
            .where(CaseEvidence.case_id == case_id)
            .order_by(CaseEvidence.created_at.desc())
        )
        return list(db.scalars(stmt).all())

    def link_alert(
        self, db: Session, case_id: uuid.UUID, alert_id: uuid.UUID
    ) -> Optional[FraudAlert]:
        stmt = select(FraudAlert).where(FraudAlert.id == alert_id)
        alert = db.scalars(stmt).first()
        if alert:
            alert.case_id = case_id
            db.flush()
        return alert


case_repo = CaseRepository()
