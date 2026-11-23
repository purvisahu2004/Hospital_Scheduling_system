
from datetime import time

from pydantic import BaseModel, Field, model_validator


# Doctor profile
class DoctorProfileCreate(BaseModel):
    specialty: str = Field(min_length=2, max_length=100)

    consultation_duration: int = Field(
        default=30,
        ge=10,
        le=120
    )


class DoctorProfileResponse(BaseModel):
    id: int
    user_id: int
    specialty: str
    consultation_duration: int

    model_config = {"from_attributes": True}


# Working hours
class AvailabilityItem(BaseModel):
    weekday: int = Field(ge=0, le=6)
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def validate_times(self):
        if self.start_time >= self.end_time:
            raise ValueError("End time must be after start time")

        return self


class AvailabilityRequest(BaseModel):
    schedules: list[AvailabilityItem]


# Break periods
class BreakItem(BaseModel):
    weekday: int = Field(ge=0, le=6)
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def validate_times(self):
        if self.start_time >= self.end_time:
            raise ValueError("Break end time must be after start time")

        return self


class BreakRequest(BaseModel):
    breaks: list[BreakItem]


from pydantic import BaseModel


class DoctorListResponse(BaseModel):
    id: int
    name: str
    email: str
    specialty: str
    consultation_duration: int
