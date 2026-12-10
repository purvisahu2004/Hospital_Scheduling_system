# CarePoint – Hospital Scheduling System

A full-stack hospital appointment scheduling application built with **FastAPI, PostgreSQL, React Native, Expo, and NativeWind**. Patients can find doctors, view available appointment slots, and manage bookings. Doctors can manage their daily appointments and update consultation status.

## 1. Technology Stack

### Backend
- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- Pydantic
- JWT authentication
- Argon2 password hashing
- Pytest

### Frontend
- React Native
- Expo
- React Native Web
- NativeWind
- TypeScript

## 2. Project Structure

```text
Hospital Scheduling System/
│
├── backend/
│   └── app/
│       ├── core/
│       │   ├── config.py
│       │   └── security.py
│       ├── database/
│       │   └── connection.py
│       ├── models/
│       ├── schemas/
│       ├── routers/
│       ├── services/
│       ├── tests/
│       ├── .env
│       ├── main.py
│       └── seed.py
│
├── frontend/
│   ├── app.json
│   ├── App.tsx
│   ├── src/
│   │   └── api.ts
│   ├── public/
│   └── package.json
│
├── requirements.txt
└── README.md
```

## 3. Features

### Authentication
- Patient and doctor registration.
- Login using email and password.
- JWT-based authentication.
- Role-based access control.
- Secure password hashing using Argon2.

### Doctor Features
- Doctor profile and specialty.
- Configure weekly working hours.
- Configure breaks.
- Set default consultation duration.
- View daily appointment dashboard.
- Start consultations.
- Complete consultations with notes and diagnosis.

### Patient Features
- Browse doctors.
- Filter doctors by specialty.
- View available appointment slots.
- Book appointments.
- View personal appointments.
- Cancel eligible appointments.

### Appointment Scheduling
- Dynamic slot generation based on doctor availability.
- Break-time validation.
- Existing appointment validation.
- Prevention of overlapping bookings.
- Cancellation allowed only at least two hours before the appointment.
- Appointment status management:
  - Scheduled
  - In Progress
  - Completed
  - Cancelled

## 4. Backend Setup

### Prerequisites
- Python 3.10 or later
- PostgreSQL
- Node.js and npm

### Step 1: Open the backend folder

```bash
cd backend
```

### Step 2: Create and activate virtual environment

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

### Step 3: Install dependencies

The `requirements.txt` file is in the project root. From the backend folder, run:

```bash
pip install -r ..\requirements.txt
```

### Step 4: Configure environment variables

Create or update:

`backend/app/.env`

Add your PostgreSQL connection string and a secret key:

```env
DATABASE_URL=postgresql+psycopg://YOUR_USERNAME:YOUR_PASSWORD@localhost:5432/YOUR_DATABASE
SECRET_KEY=YOUR_SECRET_KEY
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Replace the placeholders with your own database credentials and a securely generated secret key. Do not commit your `.env` file or share its secrets.

### Step 5: Create the PostgreSQL database

Create the database in PostgreSQL before starting the backend. Make sure its name matches the database name in `DATABASE_URL`.

### Step 6: Start the backend

Run from the `backend` folder:

```bash
uvicorn app.main:app --reload
```

Backend URL:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

## 5. Seed Database

To insert sample doctors, patients, and appointments, run from the backend folder with the virtual environment activated:

```bash
python -m app.seed
```

Sample accounts:

| Role | Email | Password |
|---|---|---|
| Doctor | rahul.doctor@example.com | Doctor@123 |
| Doctor | priya.doctor@example.com | Doctor@123 |
| Patient | amit.patient@example.com | Patient@123 |
| Patient | neha.patient@example.com | Patient@123 |
| Patient | rohan.patient@example.com | Patient@123 |

These are development sample credentials. Do not use them in production.

## 6. Frontend Setup

Open a new terminal and navigate to the frontend folder:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npx expo start --web
```

Open the local web address shown by Expo, normally:

`http://localhost:8081`

## 7. Build the Web Application

To generate the production web build:

```bash
npm run build:web
```

Expo exports the web application into the `dist` folder.

To preview the production build locally:

```bash
npx expo serve
```

The web application includes PWA manifest and icon configuration and can be installed through a supported browser.

## 8. Concurrency and Double-Booking Prevention

The booking system uses database-level and application-level validation to prevent conflicting appointments.

- The booking service locks the relevant doctor row during booking where supported by the database.
- It checks existing appointments and validates the requested time against doctor working hours and breaks.
- A partial unique database index prevents two active appointments from occupying the same doctor, date, and start time.
- Cancelled appointments are excluded from that unique index, allowing the slot to be booked again.

The application returns a conflict response when a requested slot is no longer available.

## 9. Running Tests

From the backend folder, activate the virtual environment and run:

```bash
pytest -v
```

The project tests cover authentication, doctor functionality, appointment booking, and doctor appointment workflows.

## 10. API Documentation

FastAPI provides interactive API documentation through Swagger UI:

`http://127.0.0.1:8000/docs`

Use this page to explore and test the available API endpoints.

## 11. Important Notes

- The backend must be running for the frontend to communicate with it.
- The local frontend uses `http://127.0.0.1:8000` as its default API URL.
- For deployment or access from another device, configure a publicly accessible HTTPS backend URL and update the frontend API URL and backend CORS settings.
- Configure production secrets and database credentials securely before deployment.

## 12. Postgres Reasoning 
  Why I used Postgres over another database?
  PostgreSQL was selected because it provides relational data integrity, foreign key constraints, transactions, row-level locking, and partial unique indexes.      These features are important for maintaining consistent appointment records and preventing double bookings when multiple patients attempt to reserve the same     slot.

## 13. Future Improvements

- WebSocket-based real-time appointment updates.
- Email and appointment reminders.
- Doctor and patient profile enhancements.
- Improved automated test coverage.

## Tools/Technologies used 
**Project:** CarePoint – Hospital Scheduling System  
**Backend:** FastAPI and PostgreSQL  
**Frontend:** React Native and Expo  
**Purpose:** Simplifying hospital appointment scheduling and consultation management.

## ADDED 
-websocket -based real-time appointment updates
## Deployed
deployed frontend on vercel  - https://hospitalschedulingsystem-frontend.vercel.app/
deployed backend on Render - https://hospital-scheduling-system.onrender.com/
