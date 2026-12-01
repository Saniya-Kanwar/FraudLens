"""
FastAPI dependency functions for authentication and role-based access control.

Usage in route handlers:
    current_user: User = Depends(get_current_active_user)
    admin_user:   User = Depends(require_role(UserRole.ADMIN))
"""
from typing import Callable
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.jwt import decode_token
from app.models.user import User
from app.models.enums import UserRole
from app.repositories.user_repo import user_repo

# OAuth2 bearer scheme — sets the OpenAPI "Authorize" button URL
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

_CREDENTIALS_EXC = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Validates the Bearer access token and returns the authenticated User.
    Raises HTTP 401 on any token failure.
    """
    try:
        payload = decode_token(token)
    except JWTError:
        raise _CREDENTIALS_EXC

    if payload.get("type") != "access":
        raise _CREDENTIALS_EXC

    user_id: str = payload.get("sub")
    if not user_id:
        raise _CREDENTIALS_EXC

    user = user_repo.get_by_id(db, user_id)
    if user is None:
        raise _CREDENTIALS_EXC
    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Extends get_current_user to also enforce is_active=True.
    Raises HTTP 403 for deactivated accounts (not 401, as identity is known).
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact an administrator.",
        )
    return current_user


def require_role(*allowed_roles: UserRole) -> Callable:
    """
    Returns a FastAPI dependency that enforces one of the specified roles.

    Example:
        @router.delete("/users/{id}")
        def delete(user: User = Depends(require_role(UserRole.ADMIN))):
            ...
    """
    def _check(current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operation requires role(s): {[r.value for r in allowed_roles]}",
            )
        return current_user
    return _check


# ─── Pre-built role guard shortcuts ───────────────────────────────────────────
require_admin               = require_role(UserRole.ADMIN)
require_senior_or_admin     = require_role(UserRole.ADMIN, UserRole.SENIOR_INVESTIGATOR)
require_analyst_or_above    = require_role(
    UserRole.ADMIN,
    UserRole.SENIOR_INVESTIGATOR,
    UserRole.ANALYST,
)
require_any_authenticated   = get_current_active_user   # alias for readability
