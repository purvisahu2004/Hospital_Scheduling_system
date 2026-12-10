
from datetime import date

import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.connection import SessionLocal
from app.models.doctor import Doctor
from app.models.user import User, UserRole
from app.service.websocket_manager import availability_manager


router = APIRouter(tags=["Live Availability"])


@router.websocket("/ws/doctors/{doctor_id}/availability")
async def doctor_availability_socket(
    websocket: WebSocket,
    doctor_id: int,
    appointment_date: date,
    token: str
):
    db: Session = SessionLocal()

    try:
        # 1. Validate JWT
        try:
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=[settings.ALGORITHM]
            )

            user_id = int(payload.get("sub"))

        except (jwt.InvalidTokenError, TypeError, ValueError):
            await websocket.close(
                code=1008,
                reason="Invalid authentication token"
            )
            return

        # 2. Check patient and doctor
        user = db.get(User, user_id)
        doctor = db.get(Doctor, doctor_id)

        if (
            user is None
            or not user.is_active
            or user.role != UserRole.PATIENT
            or doctor is None
        ):
            await websocket.close(
                code=1008,
                reason="Not authorized"
            )
            return

        # 3. Subscribe to this doctor's date-specific calendar
        await availability_manager.connect(
            websocket,
            doctor_id,
            appointment_date
        )

        try:
            while True:
                await websocket.receive_text()

        except WebSocketDisconnect:
            pass

        finally:
            availability_manager.disconnect(
                websocket,
                doctor_id,
                appointment_date
            )

    finally:
        db.close()
