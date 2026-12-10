import enum

from sqlalchemy import String, Boolean, DateTime, Enum
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone

from app.database.connection import Base
from app.core.encrypted_type import EncryptedString
from app.core.crypto import blind_index


class UserRole(str, enum.Enum):
    DOCTOR = "doctor"
    PATIENT = "patient"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    name: Mapped[str] = mapped_column(EncryptedString, nullable=False)

    # Encrypted, readable email (random output each time, NOT searchable)
    email: Mapped[str] = mapped_column(EncryptedString, nullable=False)

    # Blind index: deterministic, used for lookups and uniqueness
    email_hash: Mapped[str] = mapped_column(
        String(64),          # SHA-256 hex = 64 chars
        unique=True,
        index=True,
        nullable=False
    )

    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)

    role: Mapped[UserRole] = mapped_column(Enum(UserRole, name="user_role"), nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False

    )

    