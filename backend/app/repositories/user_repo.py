import uuid
from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.user import User
from app.repositories.base import BaseRepository
from app.core.security import get_password_hash


class UserRepository(BaseRepository[User]):
    def __init__(self):
        super().__init__(User)

    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        stmt = select(User).where(User.email == email.lower())
        return db.scalars(stmt).first()

    def create_user(
        self,
        db: Session,
        email: str,
        password: str,
        full_name: str,
        role: str = "ANALYST",
        is_active: bool = True,
    ) -> User:
        user = User(
            id=uuid.uuid4(),
            email=email.lower().strip(),
            password_hash=get_password_hash(password),
            full_name=full_name.strip(),
            role=role,
            is_active=is_active,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user


user_repo = UserRepository()
