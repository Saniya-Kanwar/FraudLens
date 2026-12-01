"""
User management service — creates, reads, updates users.
RBAC enforcement is applied at the route layer via Depends(require_role(...)).
"""
import uuid
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.user import User
from app.models.enums import UserRole
from app.repositories.user_repo import user_repo
from app.repositories.refresh_token_repo import refresh_token_repo
from app.schemas.auth import UserCreate, UserUpdate


def create_user(db: Session, payload: UserCreate, created_by_role: UserRole) -> User:
    """
    Creates a new user. Only ADMIN can create ADMIN or SENIOR_INVESTIGATOR accounts.
    """
    if payload.role in (UserRole.ADMIN, UserRole.SENIOR_INVESTIGATOR):
        if created_by_role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only ADMIN can create ADMIN or SENIOR_INVESTIGATOR accounts",
            )

    existing = user_repo.get_by_email(db, payload.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email address already exists",
        )

    return user_repo.create_user(
        db,
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        role=payload.role,
    )


def get_user_or_404(db: Session, user_id: uuid.UUID) -> User:
    user = user_repo.get_by_id(db, str(user_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


def update_user(
    db: Session,
    user_id: uuid.UUID,
    payload: UserUpdate,
    acting_user: User,
) -> User:
    """
    ADMIN can update any user.
    Non-admin can only update their own full_name.
    Role/is_active changes are admin-only.
    """
    target = get_user_or_404(db, user_id)

    if acting_user.role != UserRole.ADMIN and str(acting_user.id) != str(user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own profile",
        )
    if acting_user.role != UserRole.ADMIN and (payload.role is not None or payload.is_active is not None):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only ADMIN can change roles or activation status",
        )

    updates = payload.model_dump(exclude_none=True)
    return user_repo.update(db, target, updates)


def list_users(db: Session, skip: int = 0, limit: int = 50) -> List[User]:
    return user_repo.get_all(db, skip=skip, limit=min(limit, 100))


def change_password(
    db: Session,
    user: User,
    current_password: str,
    new_password: str,
) -> dict:
    from app.core.security import verify_password
    if not verify_password(current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    user.password_hash = get_password_hash(new_password)
    db.commit()
    # Revoke all refresh tokens (force re-login on all devices)
    refresh_token_repo.revoke_all_for_user(db, user.id)
    return {"detail": "Password changed successfully. Please log in again."}
