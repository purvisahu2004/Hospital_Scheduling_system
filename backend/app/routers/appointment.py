
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database.connection import get_db

from app.models.user import User, UserRole
from app.models.doctor import Doctor, DoctorAvailability, DoctorBreak
from app.models.appointment import Appointment, AppointmentStatus
from app.service.websocket_manager import availability_manager
from app.dependencies.auth import require_role

from app.schemas.appointment import (
    AvailableSlotsResponse,
    BookAppointmentRequest,
    AppointmentResponse,
    DoctorAppointmentResponse,
    CompleteAppointmentRequest,
)

from app.service.appointment_service import generate_available_slots


router = APIRouter(
    prefix="/api/appointments",
    tags=["Appointments"]
)


# =====================================================
# 1. PATIENT: GET AVAILABLE SLOTS
# =====================================================

@router.get(
    "/doctors/{doctor_id}/available-slots",
    response_model=AvailableSlotsResponse
)
def get_available_slots(
    doctor_id: int,
    appointment_date: date = Query(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_role(UserRole.PATIENT))
):
    if appointment_date < date.today():
        raise HTTPException(
            status_code=400,
            detail="Cannot check availability for a past date."
        )

    doctor = db.query(Doctor).filter(
        Doctor.id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found."
        )

    slots = generate_available_slots(
        db=db,
        doctor=doctor,
        appointment_date=appointment_date
    )

    return {
        "doctor_id": doctor.id,
        "appointment_date": appointment_date,
        "available_slots": slots
    }


# =====================================================
# 2. PATIENT: BOOK APPOINTMENT
# =====================================================

@router.post(
    "/book",
    response_model=AppointmentResponse,
    status_code=201
)
async def book_appointment(
    request: BookAppointmentRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_role(UserRole.PATIENT))
):
    ist = ZoneInfo("Asia/Kolkata")
    now = datetime.now(ist)

    if request.appointment_date < now.date():
        raise HTTPException(
            status_code=400,
            detail="Cannot book an appointment for a past date."
        )

    # Lock patient row to prevent simultaneous bookings
# by the same patient for different doctors.

    patient = db.query(User).filter(
        User.id == current_user.id
    ).with_for_update().first()

    if not patient:
        raise HTTPException(
        status_code=404,
        detail="Patient not found."
    )

    # Lock doctor row to prevent simultaneous bookings
    doctor = db.query(Doctor).filter(
        Doctor.id == request.doctor_id
    ).with_for_update().first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found."
        )

    duration = doctor.consultation_duration

    requested_start = datetime.combine(
        request.appointment_date,
        request.start_time
    )

    requested_end = requested_start + timedelta(
        minutes=duration
    )

    if requested_start <= now.replace(tzinfo=None):
        raise HTTPException(
            status_code=400,
            detail="Please select a future appointment time."
        )

    # Check doctor's working hours
    weekday = request.appointment_date.weekday()

    availability = db.query(DoctorAvailability).filter(
        DoctorAvailability.doctor_id == doctor.id,
        DoctorAvailability.weekday == weekday
    ).first()

    if not availability:
        raise HTTPException(
            status_code=400,
            detail="Doctor is not available on this day."
        )

    working_start = datetime.combine(
        request.appointment_date,
        availability.start_time
    )

    working_end = datetime.combine(
        request.appointment_date,
        availability.end_time
    )

    if (
        requested_start < working_start
        or requested_end > working_end
    ):
        raise HTTPException(
            status_code=400,
            detail="Selected time is outside doctor's working hours."
        )

    # Check slot alignment
    elapsed_seconds = (
        requested_start - working_start
    ).total_seconds()

    if elapsed_seconds % (duration * 60) != 0:
        raise HTTPException(
            status_code=400,
            detail="Selected time is not a valid appointment slot."
        )

    # Check breaks
    breaks = db.query(DoctorBreak).filter(
        DoctorBreak.doctor_id == doctor.id,
        DoctorBreak.weekday == weekday
    ).all()

    for br in breaks:
        if (
            request.start_time < br.end_time
            and requested_end.time() > br.start_time
        ):
            raise HTTPException(
                status_code=400,
                detail="Selected time overlaps doctor's break."
            )


        # Check overlapping appointments for the same patient

    patient_conflict = db.query(Appointment).filter(
        Appointment.patient_id == current_user.id,
        Appointment.appointment_date == request.appointment_date,
        Appointment.status != AppointmentStatus.CANCELLED,
        Appointment.start_time < requested_end.time(),
        Appointment.end_time > request.start_time
    ).first()

    if patient_conflict:
        raise HTTPException(
        status_code=409,
        detail="You already have an appointment during this time."
    )

    # Check overlapping appointments
    conflict = db.query(Appointment).filter(
        Appointment.doctor_id == doctor.id,
        Appointment.appointment_date == request.appointment_date,
        Appointment.status != AppointmentStatus.CANCELLED,
        Appointment.start_time < requested_end.time(),
        Appointment.end_time > request.start_time
    ).first()

    if conflict:
        raise HTTPException(
            status_code=409,
            detail="This appointment slot is already booked."
        )

    appointment = Appointment(
        doctor_id=doctor.id,
        patient_id=current_user.id,
        appointment_date=request.appointment_date,
        start_time=request.start_time,
        end_time=requested_end.time(),
        status=AppointmentStatus.SCHEDULED
    )

    db.add(appointment)

    try:
        db.commit()
        db.refresh(appointment)

        # Notify all patients viewing this doctor's calendar
        await availability_manager.broadcast_availability_changed(
        doctor.id,
        request.appointment_date
)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This appointment slot was booked by another patient."
        )

    except Exception:
        db.rollback()
        raise

    return appointment


# =====================================================
# 3. PATIENT: VIEW MY APPOINTMENTS
# =====================================================

@router.get(
    "/my",
    response_model=list[AppointmentResponse]
)
def get_my_appointments(
    db: Session = Depends(get_db),
    current_user=Depends(require_role(UserRole.PATIENT))
):
    today = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).date()

    appointments = (
        db.query(Appointment)
        .filter(
            Appointment.patient_id == current_user.id,
            Appointment.appointment_date >= today,
            Appointment.status.in_([
                AppointmentStatus.SCHEDULED,
                AppointmentStatus.IN_PROGRESS
            ])
        )
        .order_by(
            Appointment.appointment_date,
            Appointment.start_time
        )
        .all()
    )

    return appointments


# =====================================================
# 4. PATIENT: CANCEL APPOINTMENT
# =====================================================

@router.patch(
    "/{appointment_id}/cancel",
    response_model=AppointmentResponse
)
async def cancel_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_role(UserRole.PATIENT))
):
    appointment = (
        db.query(Appointment)
        .filter(
            Appointment.id == appointment_id,
            Appointment.patient_id == current_user.id
        )
        .first()
    )

    if not appointment:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found"
        )

    if appointment.status == AppointmentStatus.CANCELLED:
        raise HTTPException(
            status_code=400,
            detail="Appointment is already cancelled"
        )

    if appointment.status != AppointmentStatus.SCHEDULED:
        raise HTTPException(
            status_code=400,
            detail="Only scheduled appointments can be cancelled"
        )

    ist = ZoneInfo("Asia/Kolkata")
    now = datetime.now(ist)

    appointment_datetime = datetime.combine(
        appointment.appointment_date,
        appointment.start_time
    ).replace(tzinfo=ist)

    cancellation_deadline = (
        appointment_datetime - timedelta(hours=2)
    )

    if now > cancellation_deadline:
        raise HTTPException(
            status_code=400,
            detail="Appointments can only be cancelled at least 2 hours before the start time"
        )

    appointment.status = AppointmentStatus.CANCELLED

    db.commit()
    db.refresh(appointment)

    # The cancelled slot may now be available again
    await availability_manager.broadcast_availability_changed(
    appointment.doctor_id,
    appointment.appointment_date
)

    return appointment


# =====================================================
# 5. DOCTOR: VIEW DAILY DASHBOARD
# =====================================================

@router.get(
    "/doctor/dashboard",
    response_model=list[DoctorAppointmentResponse]
)
def doctor_dashboard(
    appointment_date: date = Query(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_role(UserRole.DOCTOR))
):
    doctor = db.query(Doctor).filter(
        Doctor.user_id == current_user.id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor profile not found"
        )

    appointments = (
        db.query(Appointment, User)
        .join(User, Appointment.patient_id == User.id)
        .filter(
            Appointment.doctor_id == doctor.id,
            Appointment.appointment_date == appointment_date,
            Appointment.status.in_([
                AppointmentStatus.SCHEDULED,
                AppointmentStatus.IN_PROGRESS
            ])
        )
        .order_by(Appointment.start_time.asc())
        .all()
    )

    result = []

    for appointment, patient in appointments:
        result.append({
            "id": appointment.id,
            "doctor_id": appointment.doctor_id,
            "patient_id": appointment.patient_id,
            "patient_name": patient.name,
            "patient_email": patient.email,
            "appointment_date": appointment.appointment_date,
            "start_time": appointment.start_time,
            "end_time": appointment.end_time,
            "status": appointment.status.value,
            "notes": appointment.notes,
            "diagnosis": appointment.diagnosis
        })

    return result


# =====================================================
# 6. DOCTOR: START APPOINTMENT
# =====================================================

@router.patch(
    "/{appointment_id}/start",
    response_model=AppointmentResponse
)
def start_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_role(UserRole.DOCTOR))
):
    # Find logged-in doctor's profile
    doctor = db.query(Doctor).filter(
        Doctor.user_id == current_user.id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor profile not found"
        )

    # Find appointment belonging to this doctor
    appointment = (
        db.query(Appointment)
        .filter(
            Appointment.id == appointment_id,
            Appointment.doctor_id == doctor.id
        )
        .with_for_update()
        .first()
    )

    if not appointment:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found"
        )

    # Only scheduled appointments can be started
    if appointment.status != AppointmentStatus.SCHEDULED:
        raise HTTPException(
            status_code=400,
            detail="Only scheduled appointments can be started"
        )

    appointment.status = AppointmentStatus.IN_PROGRESS

    db.commit()
    db.refresh(appointment)

    return appointment


# =====================================================
# 7. DOCTOR: COMPLETE APPOINTMENT
# =====================================================

@router.patch(
    "/{appointment_id}/complete"
)
def complete_appointment(
    appointment_id: int,
    request: CompleteAppointmentRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_role(UserRole.DOCTOR))
):
    doctor = db.query(Doctor).filter(
        Doctor.user_id == current_user.id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor profile not found"
        )

    appointment = (
        db.query(Appointment)
        .filter(
            Appointment.id == appointment_id,
            Appointment.doctor_id == doctor.id
        )
        .with_for_update()
        .first()
    )

    if not appointment:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found"
        )

    if appointment.status != AppointmentStatus.IN_PROGRESS:
        raise HTTPException(
            status_code=400,
            detail="Only in-progress appointments can be completed"
        )

    if not request.notes.strip():
        raise HTTPException(
            status_code=422,
            detail="Consultation notes cannot be empty"
        )

    if not request.diagnosis.strip():
        raise HTTPException(
            status_code=422,
            detail="Diagnosis cannot be empty"
        )

    appointment.notes = request.notes.strip()
    appointment.diagnosis = request.diagnosis.strip()
    appointment.status = AppointmentStatus.COMPLETED

    db.commit()
    db.refresh(appointment)

    return {
        "message": "Appointment completed successfully",
        "appointment_id": appointment.id,
        "status": appointment.status.value,
        "notes": appointment.notes,
        "diagnosis": appointment.diagnosis
    }
