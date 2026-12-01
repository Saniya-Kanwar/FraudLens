import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_analyst_or_above, require_senior_or_admin
from app.models.user import User
from app.models.enums import CaseStatus, CasePriority
from app.schemas.case import (
    CaseCreate,
    CaseUpdate,
    CaseRead,
    CaseDetailRead,
    CaseNoteCreate,
    CaseNoteRead,
    CaseEvidenceCreate,
    CaseEvidenceRead,
    CaseTransactionAdd,
    CaseTransactionRead,
)
from app.services import case_service

router = APIRouter(prefix="/cases", tags=["Case Management"])


@router.post(
    "/",
    response_model=CaseRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new fraud investigation case",
)
def create_case(
    payload: CaseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> CaseRead:
    case = case_service.create_case(db, payload, current_user)
    return CaseRead.model_validate(case)


@router.get(
    "/",
    response_model=List[CaseRead],
    summary="List investigation cases with optional filtering",
)
def list_cases(
    status: Optional[CaseStatus] = Query(None, description="Filter by case status"),
    priority: Optional[CasePriority] = Query(None, description="Filter by case priority"),
    assigned_to_user_id: Optional[uuid.UUID] = Query(None, description="Filter by assigned investigator"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> List[CaseRead]:
    cases = case_service.list_cases(
        db,
        status=status,
        priority=priority,
        assigned_to_user_id=assigned_to_user_id,
        skip=skip,
        limit=limit,
    )
    return [CaseRead.model_validate(c) for c in cases]


@router.get(
    "/{case_id}",
    response_model=CaseDetailRead,
    summary="Get full investigation case dossier (including notes, evidence, transactions, alerts)",
)
def get_case_dossier(
    case_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> CaseDetailRead:
    case = case_service.get_case_or_404(db, case_id)
    return CaseDetailRead.model_validate(case)


@router.patch(
    "/{case_id}",
    response_model=CaseRead,
    summary="Update case status, priority, or assignment",
)
def update_case(
    case_id: uuid.UUID,
    payload: CaseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> CaseRead:
    updated = case_service.update_case(db, case_id, payload, current_user)
    return CaseRead.model_validate(updated)


# --- Case Transactions ---
@router.post(
    "/{case_id}/transactions",
    response_model=CaseTransactionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Attach a suspicious transaction to an investigation case",
)
def attach_transaction(
    case_id: uuid.UUID,
    payload: CaseTransactionAdd,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> CaseTransactionRead:
    ct = case_service.attach_transaction(db, case_id, payload, current_user)
    return CaseTransactionRead.model_validate(ct)


@router.delete(
    "/{case_id}/transactions/{tx_id}",
    status_code=status.HTTP_200_OK,
    summary="Detach a transaction from an investigation case",
)
def detach_transaction(
    case_id: uuid.UUID,
    tx_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> dict:
    return case_service.detach_transaction(db, case_id, tx_id, current_user)


# --- Case Notes ---
@router.post(
    "/{case_id}/notes",
    response_model=CaseNoteRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add an investigator note to a case",
)
def add_note(
    case_id: uuid.UUID,
    payload: CaseNoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> CaseNoteRead:
    note = case_service.add_note(db, case_id, payload, current_user)
    return CaseNoteRead.model_validate(note)


@router.get(
    "/{case_id}/notes",
    response_model=List[CaseNoteRead],
    summary="List all notes attached to a case",
)
def list_notes(
    case_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> List[CaseNoteRead]:
    notes = case_service.list_notes(db, case_id)
    return [CaseNoteRead.model_validate(n) for n in notes]


# --- Case Evidence ---
@router.post(
    "/{case_id}/evidence",
    response_model=CaseEvidenceRead,
    status_code=status.HTTP_201_CREATED,
    summary="Attach digital evidence (with SHA-256 hash) to a case",
)
def add_evidence(
    case_id: uuid.UUID,
    payload: CaseEvidenceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> CaseEvidenceRead:
    evidence = case_service.add_evidence(db, case_id, payload, current_user)
    return CaseEvidenceRead.model_validate(evidence)


@router.get(
    "/{case_id}/evidence",
    response_model=List[CaseEvidenceRead],
    summary="List all evidentiary records attached to a case",
)
def list_evidence(
    case_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> List[CaseEvidenceRead]:
    evidence = case_service.list_evidence(db, case_id)
    return [CaseEvidenceRead.model_validate(e) for e in evidence]
