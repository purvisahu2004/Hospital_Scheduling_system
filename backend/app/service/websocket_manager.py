
from collections import defaultdict
from datetime import date
from typing import Dict, Set

from fastapi import WebSocket


class AvailabilityConnectionManager:

    def __init__(self):
        self.connections: Dict[str, Set[WebSocket]] = defaultdict(set)

    @staticmethod
    def room_key(doctor_id: int, appointment_date: date) -> str:
        return f"{doctor_id}:{appointment_date.isoformat()}"

    async def connect(
        self,
        websocket: WebSocket,
        doctor_id: int,
        appointment_date: date
    ):
        await websocket.accept()

        key = self.room_key(doctor_id, appointment_date)
        self.connections[key].add(websocket)

    def disconnect(
        self,
        websocket: WebSocket,
        doctor_id: int,
        appointment_date: date
    ):
        key = self.room_key(doctor_id, appointment_date)

        self.connections[key].discard(websocket)

        if not self.connections[key]:
            self.connections.pop(key, None)

    async def broadcast_availability_changed(
        self,
        doctor_id: int,
        appointment_date: date
    ):
        key = self.room_key(doctor_id, appointment_date)

        message = {
            "event": "availability_changed",
            "doctor_id": doctor_id,
            "appointment_date": appointment_date.isoformat()
        }

        stale_connections = set()

        for websocket in list(self.connections.get(key, set())):
            try:
                await websocket.send_json(message)
            except Exception:
                stale_connections.add(websocket)

        for websocket in stale_connections:
            self.disconnect(websocket, doctor_id, appointment_date)


availability_manager = AvailabilityConnectionManager()
