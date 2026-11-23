
from datetime import date, timedelta, time
from tests.conftest import TestingSessionLocal
from app.models.user import User
from app.models.doctor import Doctor, DoctorAvailability


def create_test_users_and_doctor(client):
    # Register and log in doctor
    doctor_register = client.post(
        "/api/auth/register",
        json={
            "name": "Dr. Test",
            "email": "appointmentdoctor@example.com",
            "password": "Doctor@123",
            "role": "doctor"
        }
    )
    assert doctor_register.status_code in (200, 201)

    doctor_login = client.post(
        "/api/auth/login",
        json={
            "email": "appointmentdoctor@example.com",
            "password": "Doctor@123"
        }
    )
    doctor_token = doctor_login.json()["access_token"]

    # Register and log in patient
    patient_register = client.post(
        "/api/auth/register",
        json={
            "name": "Test Patient",
            "email": "appointmentpatient@example.com",
            "password": "Patient@123",
            "role": "patient"
        }
    )
    assert patient_register.status_code in (200, 201)

    patient_login = client.post(
        "/api/auth/login",
        json={
            "email": "appointmentpatient@example.com",
            "password": "Patient@123"
        }
    )
    patient_token = patient_login.json()["access_token"]

    # Find doctor user and create doctor profile + availability
    db = TestingSessionLocal()

    try:
        doctor_user = db.query(User).filter(
            User.email == "appointmentdoctor@example.com"
        ).first()

        doctor = Doctor(
            user_id=doctor_user.id,
            specialty="Cardiology",
            consultation_duration=30
        )

        db.add(doctor)
        db.flush()

        # Choose a future weekday
        appointment_date = date.today() + timedelta(days=1)

        while appointment_date.weekday() >= 5:
            appointment_date += timedelta(days=1)

        db.add(
            DoctorAvailability(
                doctor_id=doctor.id,
                weekday=appointment_date.weekday(),
                start_time=time(9, 0),
                end_time=time(13, 0)
            )
        )

        db.commit()

        doctor_id = doctor.id

    finally:
        db.close()

    return doctor_token, patient_token, doctor_id, appointment_date


def test_patient_can_view_available_slots(client):
    _, patient_token, doctor_id, appointment_date = (
        create_test_users_and_doctor(client)
    )

    response = client.get(
        f"/api/appointments/doctors/{doctor_id}/available-slots",
        params={"appointment_date": appointment_date.isoformat()},
        headers={"Authorization": f"Bearer {patient_token}"}
    )

    assert response.status_code == 200
    assert len(response.json()["available_slots"]) > 0


def test_patient_can_book_appointment(client):
    _, patient_token, doctor_id, appointment_date = (
        create_test_users_and_doctor(client)
    )

    response = client.post(
        "/api/appointments/book",
        headers={"Authorization": f"Bearer {patient_token}"},
        json={
            "doctor_id": doctor_id,
            "appointment_date": appointment_date.isoformat(),
            "start_time": "09:00"
        }
    )

    assert response.status_code in (200, 201)
    assert response.json()["doctor_id"] == doctor_id
    assert response.json()["status"] == "Scheduled"


def test_patient_cannot_book_same_slot_twice(client):
    _, patient_token, doctor_id, appointment_date = (
        create_test_users_and_doctor(client)
    )

    booking_data = {
        "doctor_id": doctor_id,
        "appointment_date": appointment_date.isoformat(),
        "start_time": "09:00"
    }

    headers = {"Authorization": f"Bearer {patient_token}"}

    first_response = client.post(
        "/api/appointments/book",
        json=booking_data,
        headers=headers
    )

    assert first_response.status_code in (200, 201)

    second_response = client.post(
        "/api/appointments/book",
        json=booking_data,
        headers=headers
    )

    assert second_response.status_code == 409


def test_patient_can_view_own_appointments(client):
    _, patient_token, doctor_id, appointment_date = (
        create_test_users_and_doctor(client)
    )

    client.post(
        "/api/appointments/book",
        headers={"Authorization": f"Bearer {patient_token}"},
        json={
            "doctor_id": doctor_id,
            "appointment_date": appointment_date.isoformat(),
            "start_time": "09:00"
        }
    )

    response = client.get(
        "/api/appointments/my",
        headers={"Authorization": f"Bearer {patient_token}"}
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["doctor_id"] == doctor_id


def test_patient_can_cancel_appointment(client):
    _, patient_token, doctor_id, appointment_date = (
        create_test_users_and_doctor(client)
    )

    booking_response = client.post(
        "/api/appointments/book",
        headers={"Authorization": f"Bearer {patient_token}"},
        json={
            "doctor_id": doctor_id,
            "appointment_date": appointment_date.isoformat(),
            "start_time": "09:00"
        }
    )

    assert booking_response.status_code in (200, 201)

    appointment_id = booking_response.json()["id"]

    cancel_response = client.patch(
        f"/api/appointments/{appointment_id}/cancel",
        headers={"Authorization": f"Bearer {patient_token}"}
    )

    assert cancel_response.status_code == 200
