from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import List, Optional

VALID_RESERVATION_STATUSES = ("pending", "confirmed", "cancelled")


@dataclass
class ReservationPassenger:
    full_name: str
    document_id: str
    reservation_id: Optional[int] = None
    id: Optional[int] = None

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        clean_name = (self.full_name or "").strip()
        if not clean_name:
            raise ValueError("El nombre completo del pasajero es obligatorio.")
        if len(clean_name) > 150:
            raise ValueError("El nombre del pasajero no puede superar los 150 caracteres.")
        self.full_name = clean_name

        clean_doc = (self.document_id or "").strip()
        if not clean_doc:
            raise ValueError("El documento de identidad del pasajero es obligatorio.")
        if len(clean_doc) > 50:
            raise ValueError("El documento de identidad no puede superar los 50 caracteres.")
        self.document_id = clean_doc


@dataclass
class Reservation:
    user_id: int
    departure_id: int
    passenger_count: int
    unit_price_frozen: Decimal
    total_paid: Optional[Decimal] = None
    status: str = "confirmed"
    reservation_date: Optional[datetime] = None
    passengers: List[ReservationPassenger] = field(default_factory=list)
    id: Optional[int] = None

    def __post_init__(self) -> None:
        if self.total_paid is None:
            self.total_paid = Decimal(str(self.unit_price_frozen)) * int(self.passenger_count)
        self.validate()

    def validate(self) -> None:
        if int(self.user_id) <= 0:
            raise ValueError("El ID de usuario debe ser mayor a 0.")
        self.user_id = int(self.user_id)

        if int(self.departure_id) <= 0:
            raise ValueError("El ID de salida programada debe ser mayor a 0.")
        self.departure_id = int(self.departure_id)

        count = int(self.passenger_count)
        if count <= 0:
            raise ValueError("La cantidad de pasajeros debe ser mayor a 0.")
        self.passenger_count = count

        try:
            unit = Decimal(str(self.unit_price_frozen))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValueError("El precio unitario congelado debe ser válido.") from exc
        if unit <= Decimal("0.00"):
            raise ValueError("El precio unitario congelado debe ser mayor a 0.")
        self.unit_price_frozen = unit.quantize(Decimal("0.01"))

        try:
            paid = Decimal(str(self.total_paid))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValueError("El monto total debe ser válido.") from exc
        if paid < Decimal("0.00"):
            raise ValueError("El monto total no puede ser negativo.")
        self.total_paid = paid.quantize(Decimal("0.01"))

        clean_status = (self.status or "").strip().lower()
        if clean_status not in VALID_RESERVATION_STATUSES:
            raise ValueError("El estado de reserva debe ser 'pending', 'confirmed' o 'cancelled'.")
        self.status = clean_status

        if self.passengers and len(self.passengers) != self.passenger_count:
            raise ValueError(
                "La cantidad de pasajeros registrados debe coincidir con passenger_count."
            )
        for pax in self.passengers:
            pax.validate()

    def cancel(self) -> None:
        if self.status == "cancelled":
            raise ValueError("La reserva ya se encuentra cancelada.")
        self.status = "cancelled"