
import enum

from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    Time,
    DateTime,
    ForeignKey,
    Enum,
    CheckConstraint,
    Index,
)
from sqlalchemy.sql import func

from app.database.connection import Base


class AppointmentStatus(str, enum.Enum):
    SCHEDULED = "Scheduled"
    IN_PROGRESS = "In_Progress"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)

    doctor_id = Column(
        Integer,
        ForeignKey("doctors.id"),
        nullable=False,
        index=True
    )

    patient_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    appointment_date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)

    status = Column(
        Enum(AppointmentStatus),
        default=AppointmentStatus.SCHEDULED,
        nullable=False
    )

    notes = Column(String, nullable=True)
    diagnosis = Column(String, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "start_time < end_time",
            name="valid_appointment_time"
        ),
    )
    

# Unique only for appointments that are NOT cancelled.
# Supports both PostgreSQL and SQLite.
Index(
    "unique_active_doctor_appointment_slot",
    Appointment.doctor_id,
    Appointment.appointment_date,
    Appointment.start_time,
    unique=True,
    postgresql_where=(
        Appointment.status != AppointmentStatus.CANCELLED
    ),
    sqlite_where=(
        Appointment.status != AppointmentStatus.CANCELLED
    ),
)

