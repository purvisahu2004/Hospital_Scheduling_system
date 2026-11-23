from datetime import date, datetime, time, timedelta

from app.database.connection import SessionLocal
from app.core.security import hash_password

from app.models.user import User, UserRole
from app.models.doctor import Doctor, DoctorAvailability, DoctorBreak
from app.models.appointment import Appointment, AppointmentStatus


def next_weekday():
    """Return the next Monday-Friday date."""
    current = date.today() + timedelta(days=1)

    while current.weekday() >= 5:
        current += timedelta(days=1)

    return current


def previous_weekday():
    """Return a recent Monday-Friday date in the past."""
    current = date.today() - timedelta(days=1)

    while current.weekday() >= 5:
        current -= timedelta(days=1)

    return current


def get_or_create_user(db, name, email, password, role):
    user = db.query(User).filter(User.email == email).first()

    if user:
        return user

    user = User(
        name=name,
        email=email,
        hashed_password=hash_password(password),
        role=role,
        is_active=True
    )

    db.add(user)
    db.flush()

    return user


def seed_database():
    db = SessionLocal()

    try:
        # ---------------------------------
        # 1. Create doctors and patients
        # ---------------------------------

        doctor_users = [
            get_or_create_user(
                db,
                "Dr. Rahul Sharma",
                "rahul.doctor@example.com",
                "Doctor@123",
                UserRole.DOCTOR
            ),
            get_or_create_user(
                db,
                "Dr. Priya Verma",
                "priya.doctor@example.com",
                "Doctor@123",
                UserRole.DOCTOR
            )
        ]

        patient_users = [
            get_or_create_user(
                db,
                "Amit Kumar",
                "amit.patient@example.com",
                "Patient@123",
                UserRole.PATIENT
            ),
            get_or_create_user(
                db,
                "Neha Singh",
                "neha.patient@example.com",
                "Patient@123",
                UserRole.PATIENT
            ),
            get_or_create_user(
                db,
                "Rohan Patel",
                "rohan.patient@example.com",
                "Patient@123",
                UserRole.PATIENT
            )
        ]

        db.commit()

        # ---------------------------------
        # 2. Create doctor profiles
        # ---------------------------------

        doctor_details = [
            {
                "user": doctor_users[0],
                "specialty": "Cardiology",
                "duration": 30
            },
            {
                "user": doctor_users[1],
                "specialty": "Dermatology",
                "duration": 45
            }
        ]

        doctors = []

        for detail in doctor_details:
            doctor = db.query(Doctor).filter(
                Doctor.user_id == detail["user"].id
            ).first()

            if not doctor:
                doctor = Doctor(
                    user_id=detail["user"].id,
                    specialty=detail["specialty"],
                    consultation_duration=detail["duration"]
                )
                db.add(doctor)
            else:
                doctor.specialty = detail["specialty"]
                doctor.consultation_duration = detail["duration"]

            db.flush()
            doctors.append(doctor)

        db.commit()


        # ---------------------------------
        # 3. Add working hours and breaks
        # ---------------------------------

        for doctor in doctors:
            for weekday in range(5):  # Monday-Friday

                availability = db.query(DoctorAvailability).filter(
                    DoctorAvailability.doctor_id == doctor.id,
                    DoctorAvailability.weekday == weekday
                ).first()

                if not availability:
                    db.add(
                        DoctorAvailability(
                            doctor_id=doctor.id,
                            weekday=weekday,
                            start_time=time(9, 0),
                            end_time=time(13, 0)
                        )
                    )

                doctor_break = db.query(DoctorBreak).filter(
                    DoctorBreak.doctor_id == doctor.id,
                    DoctorBreak.weekday == weekday
                ).first()

                if not doctor_break:
                    db.add(
                        DoctorBreak(
                            doctor_id=doctor.id,
                            weekday=weekday,
                            start_time=time(11, 0),
                            end_time=time(11, 30)
                        )
                    )

        db.commit()

        # ---------------------------------
        # 4. Create sample appointments
        # ---------------------------------

        future_date = next_weekday()
        past_date = previous_weekday()

        sample_appointments = [
            {
                "doctor": doctors[0],
                "patient": patient_users[0],
                "appointment_date": future_date,
                "start_time": time(9, 0),
                "end_time": time(9, 30),
                "status": AppointmentStatus.SCHEDULED
            },
            {
                "doctor": doctors[1],
                "patient": patient_users[1],
                "appointment_date": future_date,
                "start_time": time(9, 0),
                "end_time": time(9, 45),
                "status": AppointmentStatus.SCHEDULED
            },
            {
                "doctor": doctors[0],
                "patient": patient_users[2],
                "appointment_date": past_date,
                "start_time": time(9, 0),
                "end_time": time(9, 30),
                "status": AppointmentStatus.COMPLETED
            }
        ]

        for item in sample_appointments:
            existing = db.query(Appointment).filter(
                Appointment.doctor_id == item["doctor"].id,
                Appointment.appointment_date == item["appointment_date"],
                Appointment.start_time == item["start_time"]
            ).first()

            if not existing:
                db.add(
                    Appointment(
                        doctor_id=item["doctor"].id,
                        patient_id=item["patient"].id,
                        appointment_date=item["appointment_date"],
                        start_time=item["start_time"],
                        end_time=item["end_time"],
                        status=item["status"],
                        notes=(
                            "Patient consultation completed."
                            if item["status"] == AppointmentStatus.COMPLETED
                            else None
                        ),
                        diagnosis=(
                            "Routine checkup completed."
                            if item["status"] == AppointmentStatus.COMPLETED
                            else None
                        )
                    )
                )

        db.commit()

        print("Database seeded successfully!")
        print("Created/verified: 2 doctors, 3 patients and sample appointments.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
