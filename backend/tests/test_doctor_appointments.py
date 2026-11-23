
from datetime import date, timedelta, time

from tests.conftest import TestingSessionLocal

from app.models.user import User
from app.models.doctor import Doctor, DoctorAvailability
from app.models.appointment import Appointment


def setup_consultation(client):

    # ---------------------------------
    # 1. Register and login doctor
    # ---------------------------------

    register_response = client.post(
        "/api/auth/register",
        json={
            "name": "Dr. Consultation",
            "email": "consultdoctor@example.com",
            "password": "Doctor@123",
            "role": "doctor"
        }
    )

    assert register_response.status_code in (200, 201), (
        f"Doctor registration failed: {register_response.text}"
    )

    doctor_login = client.post(
        "/api/auth/login",
        json={
            "email": "consultdoctor@example.com",
            "password": "Doctor@123"
        }
    )

    assert doctor_login.status_code == 200

    doctor_token = doctor_login.json()["access_token"]

    doctor_headers = {
        "Authorization": f"Bearer {doctor_token}"
    }

    # ---------------------------------
    # 2. Create doctor profile
    # ---------------------------------

    profile_response = client.post(
        "/api/doctors/profile",
        headers=doctor_headers,
        json={
            "specialty": "Cardiology",
            "consultation_duration": 30
        }
    )

    assert profile_response.status_code in (200, 201), (
        f"Doctor profile creation failed: {profile_response.text}"
    )

    # ---------------------------------
    # 3. Register and login patient
    # ---------------------------------

    patient_register = client.post(
        "/api/auth/register",
        json={
            "name": "Consultation Patient",
            "email": "consultpatient@example.com",
            "password": "Patient@123",
            "role": "patient"
        }
    )

    assert patient_register.status_code in (200, 201)

    patient_login = client.post(
        "/api/auth/login",
        json={
            "email": "consultpatient@example.com",
            "password": "Patient@123"
        }
    )

    assert patient_login.status_code == 200

    patient_token = patient_login.json()["access_token"]

    patient_headers = {
        "Authorization": f"Bearer {patient_token}"
    }

    # ---------------------------------
    # 4. Create doctor availability
    # ---------------------------------

    db = TestingSessionLocal()

    try:
        doctor_user = db.query(User).filter(
            User.email == "consultdoctor@example.com"
        ).first()

        assert doctor_user is not None, "Doctor user not found"

        doctor = db.query(Doctor).filter(
            Doctor.user_id == doctor_user.id
        ).first()

        assert doctor is not None, "Doctor profile not found"

        appointment_date = date.today() + timedelta(days=1)

        while appointment_date.weekday() >= 5:
            appointment_date += timedelta(days=1)

        availability = DoctorAvailability(
            doctor_id=doctor.id,
            weekday=appointment_date.weekday(),
            start_time=time(9, 0),
            end_time=time(13, 0)
        )

        db.add(availability)
        db.commit()

        doctor_id = doctor.id

    finally:
        db.close()

    # ---------------------------------
    # 5. Book appointment as patient
    # ---------------------------------

    booking_response = client.post(
        "/api/appointments/book",
        headers=patient_headers,
        json={
            "doctor_id": doctor_id,
            "appointment_date": appointment_date.isoformat(),
            "start_time": "09:00"
        }
    )

    print("\nBOOKING STATUS:", booking_response.status_code)
    print("BOOKING RESPONSE:", booking_response.text)

    assert booking_response.status_code in (200, 201), (
        f"Appointment booking failed: {booking_response.text}"
    )

    appointment_id = booking_response.json()["id"]

    # ---------------------------------
    # 6. Verify appointment in database
    # ---------------------------------

    db = TestingSessionLocal()

    try:
        appointment = db.query(Appointment).filter(
            Appointment.id == appointment_id
        ).first()

        print("DATABASE APPOINTMENT:", appointment)
        print("DOCTOR ID:", doctor_id)
        print("APPOINTMENT ID:", appointment_id)

        assert appointment is not None, (
            "Appointment was returned by booking API "
            "but was not found in the test database."
        )

        assert appointment.doctor_id == doctor_id

    finally:
        db.close()

    return (
        doctor_token,
        patient_token,
        doctor_id,
        appointment_id,
        appointment_date
    )


# =====================================
# TEST 1: Doctor dashboard
# =====================================

def test_doctor_can_view_dashboard(client):

    (
        doctor_token,
        _,
        doctor_id,
        appointment_id,
        appointment_date
    ) = setup_consultation(client)

    response = client.get(
        "/api/appointments/doctor/dashboard",
        params={
            "appointment_date": appointment_date.isoformat()
        },
        headers={
            "Authorization": f"Bearer {doctor_token}"
        }
    )

    assert response.status_code == 200

    assert len(response.json()) == 1

    assert response.json()[0]["id"] == appointment_id

    assert response.json()[0]["doctor_id"] == doctor_id


# =====================================
# TEST 2: Doctor starts appointment
# =====================================

def test_doctor_can_start_appointment(client):

    (
        doctor_token,
        _,
        _,
        appointment_id,
        _
    ) = setup_consultation(client)

    response = client.patch(
        f"/api/appointments/{appointment_id}/start",
        headers={
            "Authorization": f"Bearer {doctor_token}"
        }
    )

    print("\nSTART STATUS:", response.status_code)
    print("START RESPONSE:", response.text)

    assert response.status_code == 200


# =====================================
# TEST 3: Doctor completes appointment
# =====================================

def test_doctor_can_complete_appointment(client):

    (
        doctor_token,
        _,
        _,
        appointment_id,
        _
    ) = setup_consultation(client)

    # First start the appointment
    start_response = client.patch(
        f"/api/appointments/{appointment_id}/start",
        headers={
            "Authorization": f"Bearer {doctor_token}"
        }
    )

    print("\nSTART STATUS:", start_response.status_code)
    print("START RESPONSE:", start_response.text)

    assert start_response.status_code == 200

    # Then complete the appointment
    complete_response = client.patch(
        f"/api/appointments/{appointment_id}/complete",
        headers={
            "Authorization": f"Bearer {doctor_token}"
        },
        json={
            "notes": "Patient reported mild chest discomfort.",
            "diagnosis": "Requires routine cardiac evaluation."
        }
    )

    print("\nCOMPLETE STATUS:", complete_response.status_code)
    print("COMPLETE RESPONSE:", complete_response.text)

    assert complete_response.status_code == 200

    assert complete_response.json()["status"] == "Completed"

    assert complete_response.json()["notes"] == (
        "Patient reported mild chest discomfort."
    )

    assert complete_response.json()["diagnosis"] == (
        "Requires routine cardiac evaluation."
    )
