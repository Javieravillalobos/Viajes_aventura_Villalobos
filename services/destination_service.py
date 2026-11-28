from decimal import Decimal
from typing import List, Optional
from domain.destination import Destination
from persistence.destination_dao import DestinationDAO


class DestinationService:
    """Coordinación y reglas de negocio para el CRUD de Destinos."""

    def __init__(self, dao: Optional[DestinationDAO] = None) -> None:
        self.dao = dao or DestinationDAO()

    def create_destination(
        self,
        name: str,
        country: str,
        base_cost: Decimal | float | int | str,
        description: Optional[str] = None,
    ) -> Destination:
        destination = Destination(
            name=name,
            country=country,
            base_cost=Decimal(str(base_cost)),
            description=description,
            is_active=True,
        )
        return self.dao.create(destination)

    def get_destination(self, destination_id: int) -> Optional[Destination]:
        if destination_id <= 0:
            raise ValueError("El ID del destino debe ser un número positivo.")
        return self.dao.get_by_id(destination_id)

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
        if destination_id <= 0:
            raise ValueError("El ID del destino debe ser un número positivo.")

        existing = self.dao.get_by_id(destination_id)
        if existing is None:
            raise LookupError(f"No existe un destino con ID {destination_id}.")

        existing.name = name
        existing.country = country
        existing.base_cost = Decimal(str(base_cost))
        existing.description = description
        if is_active is not None:
            existing.is_active = is_active

        existing.validate()
        self.dao.update(existing)
        return existing

    def retire_destination(self, destination_id: int) -> Destination:
        """Retira el destino para nuevas ofertas conservando historial."""
        if destination_id <= 0:
            raise ValueError("El ID del destino debe ser un número positivo.")

        existing = self.dao.get_by_id(destination_id)
        if existing is None:
            raise LookupError(f"No existe un destino con ID {destination_id}.")

        existing.retire()
        self.dao.retire(destination_id)
        return existing

    def delete_destination(self, destination_id: int) -> bool:
        if destination_id <= 0:
            raise ValueError("El ID del destino debe ser un número positivo.")

        existing = self.dao.get_by_id(destination_id)
        if existing is None:
            raise LookupError(f"No existe un destino con ID {destination_id}.")

        return self.dao.delete(destination_id)