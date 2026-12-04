from dataclasses import dataclass
from datetime import datetime
from typing import Optional

VALID_TRIP_STATUSES = ("pending", "in_progress", "completed", "incident")


@dataclass
class TripProgress:
    passenger_id: int
    updated_by: int
    stage_name: str
    status: str = "in_progress"
    updated_at: Optional[datetime] = None
    id: Optional[int] = None

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        if int(self.passenger_id) <= 0:
            raise ValueError("El ID del pasajero debe ser mayor a 0.")
        self.passenger_id = int(self.passenger_id)

        if int(self.updated_by) <= 0:
            raise ValueError("El ID del usuario que actualiza debe ser mayor a 0.")
        self.updated_by = int(self.updated_by)

        clean_stage = (self.stage_name or "").strip()
        if not clean_stage:
            raise ValueError("El nombre de la etapa del viaje es obligatorio.")
        if len(clean_stage) > 100:
            raise ValueError("El nombre de la etapa no puede superar los 100 caracteres.")
        self.stage_name = clean_stage

        clean_status = (self.status or "").strip().lower()
        if clean_status not in VALID_TRIP_STATUSES:
            raise ValueError(
                "El estado debe ser 'pending', 'in_progress', 'completed' o 'incident'."
            )
        self.status = clean_status