
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database.connection import get_db
from app.models.user import User, UserRole
from app.models.doctor import (
    Doctor,
    DoctorAvailability,
    DoctorBreak
)
from app.schemas.doctor import (
    DoctorProfileCreate,
    DoctorProfileResponse,
    AvailabilityRequest,
    BreakRequest
)
from app.dependencies.auth import require_role
from fastapi import Query

from app.models.doctor import Doctor
from app.schemas.doctor import DoctorListResponse

router = APIRouter(
    prefix="/api/doctors",
    tags=["Doctor Configuration"]
)


# Helper function: get doctor profile
def get_doctor(
    db: Session,
    user_id: int
):
    doctor = db.scalar(
        select(Doctor).where(
            Doctor.user_id == user_id
        )
    )

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor profile not found"
        )

    return doctor


# 1. Create doctor profile
@router.post(
    "/profile",
    response_model=DoctorProfileResponse,
    status_code=201
)
def create_doctor_profile(
    data: DoctorProfileCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role(UserRole.DOCTOR)
    )
):

    existing_doctor = db.scalar(
        select(Doctor).where(
            Doctor.user_id == current_user.id
        )
    )

    if existing_doctor:
        raise HTTPException(
            status_code=400,
            detail="Doctor profile already exists"
        )

    doctor = Doctor(
        user_id=current_user.id,
        specialty=data.specialty.strip(),
        consultation_duration=data.consultation_duration
    )

    db.add(doctor)
    db.commit()
    db.refresh(doctor)

    return doctor


# 2. Get doctor profile
@router.get(
    "/me",
    response_model=DoctorProfileResponse
)
def get_my_doctor_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role(UserRole.DOCTOR)
    )
):

    return get_doctor(db, current_user.id)


# 3. Configure weekly availability
@router.put("/me/availability")
def configure_availability(
    data: AvailabilityRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role(UserRole.DOCTOR)
    )
):

    doctor = get_doctor(db, current_user.id)

    # Prevent duplicate weekdays
    weekdays = [item.weekday for item in data.schedules]

    if len(weekdays) != len(set(weekdays)):
        raise HTTPException(
            status_code=400,
            detail="Duplicate weekday provided"
        )

    # Remove old schedule and replace it
    try:
        db.query(DoctorAvailability).filter(
            DoctorAvailability.doctor_id == doctor.id
        ).delete(synchronize_session=False)

        for item in data.schedules:
            schedule = DoctorAvailability(
                doctor_id=doctor.id,
                weekday=item.weekday,
                start_time=item.start_time,
                end_time=item.end_time
            )

            db.add(schedule)

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Weekly availability configured successfully",
        "total_days": len(data.schedules)
    }


# 4. Configure break periods
@router.put("/me/breaks")
def configure_breaks(
    data: BreakRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role(UserRole.DOCTOR)
    )
):

    doctor = get_doctor(db, current_user.id)

    # Fetch working schedules
    schedules = db.scalars(
        select(DoctorAvailability).where(
            DoctorAvailability.doctor_id == doctor.id
        )
    ).all()

    schedule_map = {
        schedule.weekday: schedule
        for schedule in schedules
    }

    # Validate breaks against working hours
    for item in data.breaks:

        schedule = schedule_map.get(item.weekday)

        if not schedule:
            raise HTTPException(
                status_code=400,
                detail=f"No working hours configured for weekday {item.weekday}"
            )

        if (
            item.start_time < schedule.start_time
            or item.end_time > schedule.end_time
        ):
            raise HTTPException(
                status_code=400,
                detail="Break must be within working hours"
            )

    # Check overlapping breaks on the same day
    sorted_breaks = sorted(
        data.breaks,
        key=lambda item: (item.weekday, item.start_time)
    )

    for previous, current in zip(
        sorted_breaks,
        sorted_breaks[1:]
    ):
        if (
            previous.weekday == current.weekday
            and current.start_time < previous.end_time
        ):
            raise HTTPException(
                status_code=400,
                detail="Break periods cannot overlap"
            )

    try:
        db.query(DoctorBreak).filter(
            DoctorBreak.doctor_id == doctor.id
        ).delete(synchronize_session=False)

        for item in data.breaks:
            db.add(
                DoctorBreak(
                    doctor_id=doctor.id,
                    weekday=item.weekday,
                    start_time=item.start_time,
                    end_time=item.end_time
                )
            )

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Break periods configured successfully",
        "total_breaks": len(data.breaks)
    }



@router.get(
    "/",
    response_model=list[DoctorListResponse]
)
def browse_doctors(
    specialty: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user=Depends(require_role(UserRole.PATIENT))
):
    query = (
        db.query(Doctor, User)
        .join(User, Doctor.user_id == User.id)
        .filter(
            User.role == UserRole.DOCTOR,
            User.is_active == True
        )
    )

    # Filter doctors by specialty if provided
    if specialty:
        query = query.filter(
            Doctor.specialty.ilike(f"%{specialty.strip()}%")
        )

    doctors = query.order_by(User.name.asc()).all()

    result = []

    for doctor, user in doctors:
        result.append({
            "id": doctor.id,
            "name": user.name,
            "email": user.email,
            "specialty": doctor.specialty,
            "consultation_duration": doctor.consultation_duration
        })

    return result
