import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.case import Case, CaseTransaction, CaseNote, CaseEvidence
from app.models.user import User
from app.models.enums import CaseStatus, CasePriority
from app.repositories.case_repo import case_repo
from app.repositories.transaction_repo import tx_repo
from app.repositories.rule_repo import alert_repo
from app.repositories.audit_repo import audit_repo
from app.schemas.case import (
    CaseCreate,
    CaseUpdate,
    CaseNoteCreate,
    CaseEvidenceCreate,
    CaseTransactionAdd,
)


def create_case(db: Session, payload: CaseCreate, creator: User) -> Case:
    case = case_repo.create_case(
        db=db,
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        created_by_user_id=creator.id,
        assigned_to_user_id=payload.assigned_to_user_id,
    )

    # Link alerts and auto-attach corresponding transactions if provided
    if payload.alert_ids:
        for alert_id in payload.alert_ids:
            alert = alert_repo.get_by_id(db, str(alert_id))
            if alert:
                case_repo.link_alert(db, case.id, alert.id)
                # Also attach the transaction to this case if not already attached
                tx = tx_repo.get_by_id(db, str(alert.transaction_id))
                if tx:
                    try:
                        case_repo.attach_transaction(
                            db,
                            case_id=case.id,
                            transaction_id=tx.id,
                            added_by=creator.id,
                            notes=f"Auto-attached from Alert: {alert.alert_title}",
                        )
                    except Exception:
                        pass  # Already attached or duplicate

    audit_repo.log_action(
        db,
        action="CASE_CREATED",
        resource_type="CASE",
        resource_id=str(case.id),
        user_id=creator.id,
        details={"case_number": case.case_number, "priority": case.priority.value},
    )

    db.commit()
    db.refresh(case)
    return case


def get_case_or_404(db: Session, case_id: uuid.UUID) -> Case:
    case = case_repo.get_by_id(db, str(case_id))
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Case not found"
        )
    return case


def list_cases(
    db: Session,
    status: Optional[CaseStatus] = None,
    priority: Optional[CasePriority] = None,
    assigned_to_user_id: Optional[uuid.UUID] = None,
    skip: int = 0,
    limit: int = 50,
) -> List[Case]:
    return case_repo.list_filtered(
        db,
        status=status,
        priority=priority,
        assigned_to_user_id=assigned_to_user_id,
        skip=skip,
        limit=limit,
    )


def update_case(
    db: Session, case_id: uuid.UUID, payload: CaseUpdate, acting_user: User
) -> Case:
    case = get_case_or_404(db, case_id)

    updates = payload.model_dump(exclude_none=True)

    # If closing or resolving case, set closed_at
    if payload.status in (
        CaseStatus.RESOLVED_CONFIRMED_FRAUD,
        CaseStatus.RESOLVED_FALSE_POSITIVE,
        CaseStatus.CLOSED,
    ):
        updates["closed_at"] = datetime.now(timezone.utc)
        if not payload.closed_reason and not case.closed_reason:
            updates["closed_reason"] = f"Dispositioned as {payload.status.value}"

    updated = case_repo.update(db, case, updates)

    audit_repo.log_action(
        db,
        action="CASE_UPDATED",
        resource_type="CASE",
        resource_id=str(case.id),
        user_id=acting_user.id,
        details=updates,
    )

    return updated


def attach_transaction(
    db: Session, case_id: uuid.UUID, payload: CaseTransactionAdd, acting_user: User
) -> CaseTransaction:
    case = get_case_or_404(db, case_id)
    tx = tx_repo.get_by_id(db, str(payload.transaction_id))
    if not tx:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found"
        )

    # Check for existing attachment
    for ct in case.case_transactions:
        if str(ct.transaction_id) == str(payload.transaction_id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Transaction is already attached to this case",
            )

    ct = case_repo.attach_transaction(
        db=db,
        case_id=case.id,
        transaction_id=tx.id,
        added_by=acting_user.id,
        notes=payload.notes,
    )

    audit_repo.log_action(
        db,
        action="TRANSACTION_ATTACHED",
        resource_type="CASE",
        resource_id=str(case.id),
        user_id=acting_user.id,
        details={
            "transaction_id": str(tx.id),
            "amount": float(tx.amount),
            "new_case_total": float(case.total_fraud_amount),
        },
    )

    db.commit()
    db.refresh(ct)
    return ct


def detach_transaction(
    db: Session, case_id: uuid.UUID, transaction_id: uuid.UUID, acting_user: User
) -> dict:
    case = get_case_or_404(db, case_id)
    detached = case_repo.detach_transaction(db, case.id, transaction_id)
    if not detached:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction link not found on this case",
        )

    audit_repo.log_action(
        db,
        action="TRANSACTION_DETACHED",
        resource_type="CASE",
        resource_id=str(case.id),
        user_id=acting_user.id,
        details={
            "transaction_id": str(transaction_id),
            "new_case_total": float(case.total_fraud_amount),
        },
    )

    db.commit()
    return {"detail": "Transaction detached successfully"}


def add_note(
    db: Session, case_id: uuid.UUID, payload: CaseNoteCreate, author: User
) -> CaseNote:
    case = get_case_or_404(db, case_id)
    note = case_repo.add_note(
        db=db,
        case_id=case.id,
        author_id=author.id,
        content=payload.content,
        is_internal=payload.is_internal,
    )

    audit_repo.log_action(
        db,
        action="CASE_NOTE_ADDED",
        resource_type="CASE",
        resource_id=str(case.id),
        user_id=author.id,
        details={"is_internal": payload.is_internal},
    )

    db.commit()
    db.refresh(note)
    return note


def list_notes(db: Session, case_id: uuid.UUID) -> List[CaseNote]:
    get_case_or_404(db, case_id)
    return case_repo.list_notes(db, case_id)


def add_evidence(
    db: Session, case_id: uuid.UUID, payload: CaseEvidenceCreate, uploader: User
) -> CaseEvidence:
    case = get_case_or_404(db, case_id)
    evidence = case_repo.add_evidence(
        db=db,
        case_id=case.id,
        uploaded_by=uploader.id,
        file_name=payload.file_name,
        file_url=payload.file_url,
        file_hash=payload.file_hash,
        file_size_bytes=payload.file_size_bytes,
        evidence_type=payload.evidence_type,
        description=payload.description,
    )

    audit_repo.log_action(
        db,
        action="CASE_EVIDENCE_UPLOADED",
        resource_type="CASE",
        resource_id=str(case.id),
        user_id=uploader.id,
        details={
            "file_name": payload.file_name,
            "evidence_type": payload.evidence_type,
            "file_hash": payload.file_hash,
        },
    )

    db.commit()
    db.refresh(evidence)
    return evidence


def list_evidence(db: Session, case_id: uuid.UUID) -> List[CaseEvidence]:
    get_case_or_404(db, case_id)
    return case_repo.list_evidence(db, case_id)
