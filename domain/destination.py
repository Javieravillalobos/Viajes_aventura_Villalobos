from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Optional


@dataclass
class Destination:
    name: str
    country: str
    base_cost: Decimal
    description: Optional[str] = None
    is_active: bool = True
    id: Optional[int] = None

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        clean_name = (self.name or "").strip()
        if not clean_name:
            raise ValueError("El nombre del destino es obligatorio.")
        if len(clean_name) > 120:
            raise ValueError("El nombre del destino no puede superar los 120 caracteres.")
        self.name = clean_name

        clean_country = (self.country or "").strip()
        if not clean_country:
            raise ValueError("El país del destino es obligatorio.")
        if len(clean_country) > 100:
            raise ValueError("El país no puede superar los 100 caracteres.")
        self.country = clean_country

        try:
            cost = Decimal(str(self.base_cost))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValueError("El costo base debe ser un número válido.") from exc

        if cost < Decimal("0.00"):
            raise ValueError("El costo base no puede ser negativo.")
        self.base_cost = cost.quantize(Decimal("0.01"))

        if self.description is not None:
            stripped_desc = self.description.strip()
            self.description = stripped_desc if stripped_desc else None

        self.is_active = bool(self.is_active)

    def retire(self) -> None:
        """Retira el destino para nuevas ofertas sin borrar su historial."""
        self.is_active = False

    def activate(self) -> None:
        """Reactiva el destino para nuevas ofertas."""
        self.is_active = True