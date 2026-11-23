
from sqlalchemy import (
    String,
    Integer,
    ForeignKey,
    Time,
    UniqueConstraint,
    CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column
from datetime import time

from app.database.connection import Base


class Doctor(Base):
    __tablename__ = "doctors"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )

    specialty: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    consultation_duration: Mapped[int] = mapped_column(
        Integer,
        default=30,
        nullable=False
    )


class DoctorAvailability(Base):
    __tablename__ = "doctor_availability"

    __table_args__ = (
        UniqueConstraint(
            "doctor_id",
            "weekday",
            name="unique_doctor_weekday"
        ),
        CheckConstraint(
            "weekday >= 0 AND weekday <= 6",
            name="valid_weekday"
        ),
        CheckConstraint(
            "start_time < end_time",
            name="valid_working_hours"
        )
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    doctor_id: Mapped[int] = mapped_column(
        ForeignKey("doctors.id", ondelete="CASCADE"),
        nullable=False
    )

    # Monday = 0, Sunday = 6
    weekday: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    start_time: Mapped[time] = mapped_column(
        Time,
        nullable=False
    )

    end_time: Mapped[time] = mapped_column(
        Time,
        nullable=False
    )


class DoctorBreak(Base):
    __tablename__ = "doctor_breaks"

    __table_args__ = (
        CheckConstraint(
            "weekday >= 0 AND weekday <= 6",
            name="valid_break_weekday"
        ),
        CheckConstraint(
            "start_time < end_time",
            name="valid_break_duration"
        )
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    doctor_id: Mapped[int] = mapped_column(
        ForeignKey("doctors.id", ondelete="CASCADE"),
        nullable=False
    )

    weekday: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    start_time: Mapped[time] = mapped_column(
        Time,
        nullable=False
    )

    end_time: Mapped[time] = mapped_column(
        Time,
        nullable=False
    )
