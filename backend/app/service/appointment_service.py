
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.doctor import (
    Doctor,
    DoctorAvailability,
    DoctorBreak,
)
from app.models.appointment import (
    Appointment,
    AppointmentStatus,
)


def generate_available_slots(
    db: Session,
    doctor: Doctor,
    appointment_date
):
    weekday = appointment_date.weekday()

    # Find doctor's working hours for this weekday
    availability = db.query(DoctorAvailability).filter(
        DoctorAvailability.doctor_id == doctor.id,
        DoctorAvailability.weekday == weekday
    ).first()

    if not availability:
        return []

    duration = doctor.consultation_duration

    # Get doctor's breaks
    breaks = db.query(DoctorBreak).filter(
        DoctorBreak.doctor_id == doctor.id,
        DoctorBreak.weekday == weekday
    ).all()

    # Get existing appointments
    appointments = db.query(Appointment).filter(
        Appointment.doctor_id == doctor.id,
        Appointment.appointment_date == appointment_date,
        Appointment.status != AppointmentStatus.CANCELLED
    ).all()

    available_slots = []

    current = datetime.combine(
        appointment_date,
        availability.start_time
    )

    working_end = datetime.combine(
        appointment_date,
        availability.end_time
    )

    while current + timedelta(minutes=duration) <= working_end:

        slot_end = current + timedelta(minutes=duration)

        # Check whether slot overlaps a break
        overlaps_break = any(
            current.time() < br.end_time
            and slot_end.time() > br.start_time
            for br in breaks
        )

        # Check whether slot overlaps an existing appointment
        overlaps_appointment = any(
            current.time() < appt.end_time
            and slot_end.time() > appt.start_time
            for appt in appointments
        )

        if not overlaps_break and not overlaps_appointment:
            available_slots.append({
                "start_time": current.time(),
                "end_time": slot_end.time()
            })

        current = slot_end

    return available_slots
