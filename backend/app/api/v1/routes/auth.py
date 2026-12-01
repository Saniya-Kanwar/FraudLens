"""
POST /auth/login     — issue access + refresh tokens
POST /auth/refresh   — rotate refresh token
POST /auth/logout    — revoke refresh token
"""
from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.auth import TokenResponse, RefreshRequest, LogoutRequest
from app.services.auth_service import login, refresh_tokens, logout

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Login — obtain access + refresh tokens",
)
def route_login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    """
    Accepts OAuth2 form body (username=email, password).
    Returns a short-lived access token and a rotatable refresh token.
    """
    return login(db, form_data.username, form_data.password)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh — rotate refresh token and obtain new access token",
)
def route_refresh(
    body: RefreshRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    return refresh_tokens(db, body.refresh_token)


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="Logout — revoke the refresh token",
)
def route_logout(
    body: LogoutRequest,
    db: Session = Depends(get_db),
) -> dict:
    return logout(db, body.refresh_token)
