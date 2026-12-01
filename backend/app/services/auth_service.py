"""
Auth Service — orchestrates login, token refresh, and logout business logic.
Keeps route handlers thin and testable.
"""
from datetime import timezone
from typing import Tuple

from fastapi import HTTPException, status
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.jwt import create_access_token, create_refresh_token, decode_token
from app.core.security import verify_password, get_password_hash
from app.core.config import settings
from app.models.user import User
from app.repositories.user_repo import user_repo
from app.repositories.refresh_token_repo import refresh_token_repo
from app.schemas.auth import TokenResponse


def _token_response(access: str, refresh: str) -> TokenResponse:
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


def login(db: Session, email: str, password: str) -> TokenResponse:
    """
    Validates credentials, issues access + refresh tokens.
    Uses constant-time password verification to prevent timing attacks.
    """
    user = user_repo.get_by_email(db, email)
    # Constant-time guard: always verify even if user is None
    dummy_hash = "$pbkdf2_sha256$1$aa$bb"
    is_valid = verify_password(password, user.password_hash if user else dummy_hash)

    if not user or not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    access = create_access_token(str(user.id), user.role.value)
    refresh, expires_at = create_refresh_token(str(user.id))

    # Persist refresh token (storable JTI + hash)
    payload = decode_token(refresh)
    refresh_token_repo.create_token(
        db,
        user_id=user.id,
        jti=payload["jti"],
        raw_token=refresh,
        expires_at=expires_at,
    )
    return _token_response(access, refresh)


def refresh_tokens(db: Session, raw_refresh_token: str) -> TokenResponse:
    """
    Validates a refresh token, revokes it, and issues a new pair (rotation).
    """
    try:
        payload = decode_token(raw_refresh_token)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is not a refresh token",
        )

    jti = payload.get("jti")
    rt = refresh_token_repo.get_valid_by_jti(db, jti)
    if rt is None or not refresh_token_repo.verify_hash(raw_refresh_token, rt):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked or is invalid",
        )

    user = user_repo.get_by_id(db, payload["sub"])
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or deactivated",
        )

    # Revoke old token (rotation)
    refresh_token_repo.revoke(db, rt)

    # Issue new pair
    access = create_access_token(str(user.id), user.role.value)
    new_refresh, new_expires = create_refresh_token(str(user.id))
    new_payload = decode_token(new_refresh)
    refresh_token_repo.create_token(
        db,
        user_id=user.id,
        jti=new_payload["jti"],
        raw_token=new_refresh,
        expires_at=new_expires,
    )
    return _token_response(access, new_refresh)


def logout(db: Session, raw_refresh_token: str) -> dict:
    """
    Revokes the provided refresh token, invalidating the session.
    """
    try:
        payload = decode_token(raw_refresh_token)
    except JWTError:
        # Already expired/invalid — treat as already logged out
        return {"detail": "Logged out"}

    jti = payload.get("jti")
    rt = refresh_token_repo.get_valid_by_jti(db, jti)
    if rt:
        refresh_token_repo.revoke(db, rt)
    return {"detail": "Logged out successfully"}
