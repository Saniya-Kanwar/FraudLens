import hashlib
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories.base import BaseRepository


def _sha256(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class RefreshTokenRepository(BaseRepository[RefreshToken]):
    def __init__(self):
        super().__init__(RefreshToken)

    def create_token(
        self,
        db: Session,
        user_id: uuid.UUID,
        jti: str,
        raw_token: str,
        expires_at: datetime,
    ) -> RefreshToken:
        rt = RefreshToken(
            jti=jti,
            user_id=user_id,
            token_hash=_sha256(raw_token),
            is_revoked=False,
            expires_at=expires_at,
            created_at=datetime.now(timezone.utc),
        )
        db.add(rt)
        db.commit()
        db.refresh(rt)
        return rt

    def get_valid_by_jti(self, db: Session, jti: str) -> Optional[RefreshToken]:
        """Returns a non-revoked, non-expired token by JTI."""
        now = datetime.now(timezone.utc)
        stmt = (
            select(RefreshToken)
            .where(
                RefreshToken.jti == jti,
                RefreshToken.is_revoked == False,
                RefreshToken.expires_at > now,
            )
        )
        return db.scalars(stmt).first()

    def revoke(self, db: Session, rt: RefreshToken) -> None:
        rt.is_revoked = True
        rt.revoked_at = datetime.now(timezone.utc)
        db.commit()

    def revoke_all_for_user(self, db: Session, user_id: uuid.UUID) -> int:
        """Revokes every active token for a user (e.g., on password change). Returns count revoked."""
        now = datetime.now(timezone.utc)
        stmt = select(RefreshToken).where(
            RefreshToken.user_id == str(user_id),
            RefreshToken.is_revoked == False,
        )
        tokens = list(db.scalars(stmt).all())
        for rt in tokens:
            rt.is_revoked = True
            rt.revoked_at = now
        db.commit()
        return len(tokens)

    def verify_hash(self, raw_token: str, rt: RefreshToken) -> bool:
        return _sha256(raw_token) == rt.token_hash


refresh_token_repo = RefreshTokenRepository()
