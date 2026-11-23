
from datetime import date, time
from pydantic import BaseModel
from typing import Optional

class AvailableSlot(BaseModel):
    start_time: time
    end_time: time


class AvailableSlotsResponse(BaseModel):
    doctor_id: int
    appointment_date: date
    available_slots: list[AvailableSlot]



class BookAppointmentRequest(BaseModel):
    doctor_id: int
    appointment_date: date
    start_time: time


class AppointmentResponse(BaseModel):
    id: int
    doctor_id: int
    patient_id: int
    appointment_date: date
    start_time: time
    end_time: time
    status: str

    class Config:
        from_attributes = True


from pydantic import BaseModel
from datetime import date, time
from typing import Optional


class DoctorAppointmentResponse(BaseModel):
    id: int
    doctor_id: int
    patient_id: int
    patient_name: str
    patient_email: str
    appointment_date: date
    start_time: time
    end_time: time
    status: str
    notes: Optional[str] = None
    diagnosis: Optional[str] = None

    class Config:
        from_attributes = True


class CompleteAppointmentRequest(BaseModel):
    notes: str
    diagnosis: str
