from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import List, Optional


@dataclass
class PackageDestinationItem:
    destination_id: int
    visit_order: int

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        if int(self.destination_id) <= 0:
            raise ValueError("El ID del destino debe ser mayor a 0.")
        self.destination_id = int(self.destination_id)

        if int(self.visit_order) <= 0:
            raise ValueError("El orden de visita debe ser mayor a 0.")
        self.visit_order = int(self.visit_order)


@dataclass
class TravelPackage:
    name: str
    description: Optional[str] = None
    is_active: bool = True
    destinations: List[PackageDestinationItem] = field(default_factory=list)
    id: Optional[int] = None

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        clean_name = (self.name or "").strip()
        if not clean_name:
            raise ValueError("El nombre del paquete es obligatorio.")
        if len(clean_name) > 150:
            raise ValueError("El nombre del paquete no puede superar los 150 caracteres.")
        self.name = clean_name

        if self.description is not None:
            stripped = self.description.strip()
            self.description = stripped if stripped else None

        self.is_active = bool(self.is_active)

        if len(self.destinations) < 2:
            raise ValueError("Un paquete turístico debe incluir al menos dos destinos.")

        seen_dests = set()
        seen_orders = set()
        for item in self.destinations:
            item.validate()
            if item.destination_id in seen_dests:
                raise ValueError("No se puede repetir el mismo destino en un paquete.")
            if item.visit_order in seen_orders:
                raise ValueError("No se puede repetir el orden de visita en un paquete.")
            seen_dests.add(item.destination_id)
            seen_orders.add(item.visit_order)


@dataclass
class PackageDeparture:
    package_id: int
    start_date: date
    end_date: date
    price: Decimal
    total_slots: int
    available_slots: Optional[int] = None
    id: Optional[int] = None

    def __post_init__(self) -> None:
        if self.available_slots is None:
            self.available_slots = self.total_slots
        self.validate()

    def validate(self) -> None:
        if int(self.package_id) <= 0:
            raise ValueError("El ID del paquete debe ser mayor a 0.")
        self.package_id = int(self.package_id)

        if isinstance(self.start_date, str):
            self.start_date = date.fromisoformat(self.start_date.strip())
        if isinstance(self.end_date, str):
            self.end_date = date.fromisoformat(self.end_date.strip())

        if self.end_date < self.start_date:
            raise ValueError("La fecha de término no puede ser anterior a la fecha de inicio.")

        try:
            cost = Decimal(str(self.price))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValueError("El precio de la salida debe ser un número válido.") from exc

        if cost <= Decimal("0.00"):
            raise ValueError("El precio de la salida debe ser mayor a 0.")
        self.price = cost.quantize(Decimal("0.01"))

        total = int(self.total_slots)
        if total <= 0:
            raise ValueError("La capacidad total de cupos debe ser mayor a 0.")
        self.total_slots = total

        avail = int(self.available_slots)
        if avail < 0 or avail > self.total_slots:
            raise ValueError("Los cupos disponibles deben estar entre 0 y el total de cupos.")
        self.available_slots = avail