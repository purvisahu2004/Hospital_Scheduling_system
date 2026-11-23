
def test_patient_registration(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Test Patient",
            "email": "testpatient@example.com",
            "password": "Test@123",
            "role": "patient"
        }
    )

    assert response.status_code in (200, 201)


def test_patient_login(client):
    # First register the patient
    client.post(
        "/api/auth/register",
        json={
            "name": "Test Patient",
            "email": "loginpatient@example.com",
            "password": "Test@123",
            "role": "patient"
        }
    )

    # Then log in
    response = client.post(
        "/api/auth/login",
        json={
            "email": "loginpatient@example.com",
            "password": "Test@123"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()


def test_get_current_user(client):
    # Register
    client.post(
        "/api/auth/register",
        json={
            "name": "Test Patient",
            "email": "mepatient@example.com",
            "password": "Test@123",
            "role": "patient"
        }
    )

    # Login
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "mepatient@example.com",
            "password": "Test@123"
        }
    )

    token = login_response.json()["access_token"]

    # Access protected endpoint
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["email"] == "mepatient@example.com"
