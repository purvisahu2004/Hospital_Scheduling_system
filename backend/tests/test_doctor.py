
def register_and_login(client, name, email, password, role):
    register_response = client.post(
        "/api/auth/register",
        json={
            "name": name,
            "email": email,
            "password": password,
            "role": role
        }
    )

    assert register_response.status_code in (200, 201)

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert login_response.status_code == 200

    return login_response.json()["access_token"]


def test_doctor_can_create_profile(client):
    token = register_and_login(
        client,
        "Dr. Test",
        "doctor1@example.com",
        "Doctor@123",
        "doctor"
    )

    response = client.post(
        "/api/doctors/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "specialty": "Cardiology",
            "consultation_duration": 30
        }
    )

    assert response.status_code in (200, 201)
    assert response.json()["specialty"] == "Cardiology"


def test_doctor_can_get_own_profile(client):
    token = register_and_login(
        client,
        "Dr. Profile",
        "doctor2@example.com",
        "Doctor@123",
        "doctor"
    )

    client.post(
        "/api/doctors/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "specialty": "Dermatology",
            "consultation_duration": 45
        }
    )

    response = client.get(
        "/api/doctors/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["specialty"] == "Dermatology"
    assert response.json()["consultation_duration"] == 45


def test_patient_cannot_create_doctor_profile(client):
    token = register_and_login(
        client,
        "Test Patient",
        "patient1@example.com",
        "Patient@123",
        "patient"
    )

    response = client.post(
        "/api/doctors/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "specialty": "Cardiology",
            "consultation_duration": 30
        }
    )

    assert response.status_code == 403


def test_patient_can_browse_doctors(client):
    doctor_token = register_and_login(
        client,
        "Dr. Rahul",
        "rahul@example.com",
        "Doctor@123",
        "doctor"
    )

    client.post(
        "/api/doctors/profile",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "specialty": "Cardiology",
            "consultation_duration": 30
        }
    )

    patient_token = register_and_login(
        client,
        "Test Patient",
        "patient2@example.com",
        "Patient@123",
        "patient"
    )

    response = client.get(
        "/api/doctors/",
        headers={"Authorization": f"Bearer {patient_token}"}
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["specialty"] == "Cardiology"


def test_patient_can_filter_doctors_by_specialty(client):
    doctor_token = register_and_login(
        client,
        "Dr. Priya",
        "priya@example.com",
        "Doctor@123",
        "doctor"
    )

    client.post(
        "/api/doctors/profile",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "specialty": "Cardiology",
            "consultation_duration": 30
        }
    )

    patient_token = register_and_login(
        client,
        "Test Patient",
        "patient3@example.com",
        "Patient@123",
        "patient"
    )

    response = client.get(
        "/api/doctors/?specialty=cardio",
        headers={"Authorization": f"Bearer {patient_token}"}
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["specialty"] == "Cardiology"
