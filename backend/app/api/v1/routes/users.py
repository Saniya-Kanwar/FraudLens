"""
GET  /users/me          — authenticated user's own profile
POST /users/            — create new user (ADMIN only)
GET  /users/            — list users (SENIOR_INVESTIGATOR+)
GET  /users/{id}        — get user by id (SENIOR_INVESTIGATOR+)
PATCH /users/{id}       — update user (ADMIN for role; self for name)
POST /users/me/change-password — change own password (any authenticated user)
"""
import uuid
from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import (
    get_current_active_user,
    require_admin,
    require_senior_or_admin,
)
from app.models.user import User
from app.schemas.auth import UserRead, UserCreate, UserUpdate, ChangePasswordRequest
from app.services import user_service

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserRead,
    summary="Get current authenticated user profile",
)
def get_me(current_user: User = Depends(get_current_active_user)) -> User:
    return current_user


@router.post(
    "/me/change-password",
    status_code=status.HTTP_200_OK,
    summary="Change current user's password",
)
def change_password(
    body: ChangePasswordRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> dict:
    return user_service.change_password(
        db, current_user, body.current_password, body.new_password
    )


@router.post(
    "/",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user (ADMIN only)",
)
def create_user(
    payload: UserCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> User:
    return user_service.create_user(db, payload, admin.role)


@router.get(
    "/",
    response_model=List[UserRead],
    summary="List all users (SENIOR_INVESTIGATOR or above)",
)
def list_users(
    skip: int = 0,
    limit: int = 50,
    _: User = Depends(require_senior_or_admin),
    db: Session = Depends(get_db),
) -> List[User]:
    return user_service.list_users(db, skip=skip, limit=limit)


@router.get(
    "/{user_id}",
    response_model=UserRead,
    summary="Get a user by ID (SENIOR_INVESTIGATOR or above)",
)
def get_user(
    user_id: uuid.UUID,
    _: User = Depends(require_senior_or_admin),
    db: Session = Depends(get_db),
) -> User:
    return user_service.get_user_or_404(db, user_id)


@router.patch(
    "/{user_id}",
    response_model=UserRead,
    summary="Update a user (ADMIN for role changes; self for name)",
)
def update_user(
    user_id: uuid.UUID,
    payload: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> User:
    return user_service.update_user(db, user_id, payload, current_user)
