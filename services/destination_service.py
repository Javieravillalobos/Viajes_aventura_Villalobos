from decimal import Decimal, InvalidOperation
from typing import List, Optional
from domain.destination import Destination
from persistence.destination_dao import DestinationDAO
from services.auth_service import AuthService


def _to_decimal(value: Decimal | float | int | str) -> Decimal:
    if isinstance(value, bool):
        raise ValueError("El costo base no es un número válido.")
    if isinstance(value, Decimal):
        parsed = value
    else:
        raw = str(value).strip().replace(",", ".")
        if not raw:
            raise ValueError("El costo base es obligatorio.")
        try:
            parsed = Decimal(raw)
        except InvalidOperation as exc:
            raise ValueError("El costo base no es un número válido.") from exc

    if not parsed.is_finite():
        raise ValueError("El costo base debe ser un número finito.")
    return parsed


class DestinationService:
    """Coordinación y reglas de negocio para el CRUD de Destinos."""

    def __init__(
        self,
        dao: Optional[DestinationDAO] = None,
        auth_service: Optional[AuthService] = None,
    ) -> None:
        self.dao = dao or DestinationDAO()
        self.auth_service = auth_service or AuthService()

    def create_destination(
        self,
        name: str,
        country: str,
        base_cost: Decimal | float | int | str,
        description: Optional[str] = None,
    ) -> Destination:
        self.auth_service.require_admin()
        destination = Destination(
            name=name,
            country=country,
            base_cost=_to_decimal(base_cost),
            description=description,
            is_active=True,
        )
        return self.dao.create(destination)

    def get_destination(self, destination_id: int) -> Optional[Destination]:
        clean_id = int(destination_id)
        if clean_id <= 0:
            raise ValueError("El ID del destino debe ser un número positivo.")
        return self.dao.get_by_id(clean_id)

    def list_destinations(self, only_active: bool = False) -> List[Destination]:
        return self.dao.list_all(only_active=only_active)

    def update_destination(
        self,
        destination_id: int,
        name: str,
        country: str,
        base_cost: Decimal | float | int | str,
        description: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Destination:
        self.auth_service.require_admin()
        clean_id = int(destination_id)
        if clean_id <= 0:
            raise ValueError("El ID del destino debe ser un número positivo.")

        existing = self.dao.get_by_id(clean_id)
        if existing is None:
            raise LookupError(f"No existe un destino con ID {clean_id}.")

        existing.name = name
        existing.country = country
        existing.base_cost = _to_decimal(base_cost)
        existing.description = description
        if is_active is not None:
            existing.is_active = bool(is_active)

        existing.validate()
        self.dao.update(existing)
        return existing

    def retire_destination(self, destination_id: int) -> Destination:
        """Retira el destino para nuevas ofertas conservando historial."""
        self.auth_service.require_admin()
        clean_id = int(destination_id)
        if clean_id <= 0:
            raise ValueError("El ID del destino debe ser un número positivo.")

        existing = self.dao.get_by_id(clean_id)
        if existing is None:
            raise LookupError(f"No existe un destino con ID {clean_id}.")

        existing.retire()
        self.dao.retire(clean_id)
        return existing

    def delete_destination(self, destination_id: int) -> bool:
        self.auth_service.require_admin()
        clean_id = int(destination_id)
        if clean_id <= 0:
            raise ValueError("El ID del destino debe ser un número positivo.")

        existing = self.dao.get_by_id(clean_id)
        if existing is None:
            raise LookupError(f"No existe un destino con ID {clean_id}.")

        return self.dao.delete(clean_id)