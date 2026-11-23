
import requests
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

BASE_URL = "http://127.0.0.1:8000"

# Two different patient accounts
patients = [
    {
        "email": "amit.patient@example.com",
        "password": "Patient@123"
    },
    {
        "email": "neha.patient@example.com",
        "password": "Patient@123"
    }
]

# Login both patients
tokens = []

for patient in patients:
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json=patient
    )

    print("LOGIN:", response.status_code)

    response.raise_for_status()
    tokens.append(response.json()["access_token"])


# Find the next weekday
appointment_date = date.today() + timedelta(days=1)

while appointment_date.weekday() >= 5:
    appointment_date += timedelta(days=1)


# Both patients request exactly the same slot
booking_data = {
    "doctor_id": 1,
    "appointment_date": appointment_date.isoformat(),
    "start_time": "12:00:00"
}


def book_appointment(token):
    return requests.post(
        f"{BASE_URL}/api/appointments/book",
        json=booking_data,
        headers={
            "Authorization": f"Bearer {token}"
        }
    )


# Send both requests concurrently
with ThreadPoolExecutor(max_workers=2) as executor:
    futures = [
        executor.submit(book_appointment, token)
        for token in tokens
    ]

    results = [future.result() for future in futures]


# Display results
for index, response in enumerate(results, start=1):
    print(f"\nPATIENT {index}")
    print("STATUS:", response.status_code)
    print("RESPONSE:", response.text)

print("\nFINAL STATUS CODES:",
      [response.status_code for response in results])
