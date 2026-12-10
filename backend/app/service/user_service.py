from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from app.core.crypto import blind_index
from app.core.security import hash_password   # your existing argon2 function


def create_user(db: Session, name: str, email: str, password: str, role: UserRole) -> User:
    # Check for an existing user via the blind index
    existing = db.execute(
        select(User).where(User.email_hash == blind_index(email))
    ).scalar_one_or_none()
    if existing:
        raise ValueError("Email already registered")

    user = User(
        name=name,
        email=email,
        email_hash=blind_index(email),
        hashed_password=hash_password(password),
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.execute(
        select(User).where(User.email_hash == blind_index(email))
    ).scalar_one_or_none()