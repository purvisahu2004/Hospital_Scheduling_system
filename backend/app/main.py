

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.connection import Base, engine
from app.routers.availability_ws import router as availability_ws_router
# Import models so SQLAlchemy registers all tables
from app.models.user import User
from app.models.doctor import Doctor, DoctorAvailability, DoctorBreak
from app.models.appointment import Appointment

from app.routers.auth import router as auth_router
from app.routers.doctor import router as doctor_router
from app.routers.appointment import router as appointment_router


app = FastAPI(
    title="CrestCode Hospital Scheduling System",
    description="Hospital Appointment and Scheduling API",
    version="1.0.0"
)

# Allow requests from the Expo frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8081",
        "http://127.0.0.1:8081"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create database tables
Base.metadata.create_all(bind=engine)

# Register API routers
app.include_router(auth_router)
app.include_router(doctor_router)
app.include_router(appointment_router)


@app.get("/")
def home():
    return {
        "message": "Hospital Scheduling API is running"
    }
