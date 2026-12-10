from datetime import date
from decimal import Decimal, InvalidOperation
from typing import List, Optional, Sequence, Tuple
from domain.package import PackageDeparture, PackageDestinationItem, TravelPackage
from persistence.destination_dao import DestinationDAO
from persistence.package_dao import PackageDAO
from services.auth_service import AuthService


def _to_decimal(value: Decimal | int | float | str) -> Decimal:
    if isinstance(value, bool):
        raise ValueError("El precio debe ser un número válido.")
    if isinstance(value, Decimal):
        parsed = value
    else:
        raw = str(value).strip().replace(",", ".")
        if not raw:
            raise ValueError("El precio es obligatorio.")
        try:
            parsed = Decimal(raw)
        except InvalidOperation as exc:
            raise ValueError("El precio debe ser un número válido.") from exc

    if not parsed.is_finite():
        raise ValueError("El precio debe ser un número finito.")
    return parsed


class PackageService:
    """Reglas de negocio para paquetes turísticos y salidas programadas."""

    def __init__(
        self,
        package_dao: Optional[PackageDAO] = None,
        destination_dao: Optional[DestinationDAO] = None,
        auth_service: Optional[AuthService] = None,
    ) -> None:
        self.package_dao = package_dao or PackageDAO()
        self.destination_dao = destination_dao or DestinationDAO()
        self.auth_service = auth_service or AuthService()

    def create_package(
        self,
        name: str,
        destinations_with_order: Sequence[Tuple[int, int]],
        description: Optional[str] = None,
        is_active: bool = True,
    ) -> TravelPackage:
        """Crea un paquete con itinerario ordenado (solo rol admin)."""
        self.auth_service.require_admin()

        if (
            isinstance(destinations_with_order, (str, bytes))
            or not hasattr(destinations_with_order, "__iter__")
            or not destinations_with_order
        ):
            raise ValueError("El paquete debe incluir al menos dos destinos.")

        if len(destinations_with_order) < 2:
            raise ValueError("El paquete debe incluir al menos dos destinos.")

        items: List[PackageDestinationItem] = []
        seen_dest_ids = set()
        seen_orders = set()

        for entry in destinations_with_order:
            if not isinstance(entry, (tuple, list)) or len(entry) != 2:
                raise ValueError(
                    "Cada elemento del itinerario debe incluir ID de destino y orden de visita."
                )
            raw_dest_id, raw_order = entry
            clean_dest_id = int(raw_dest_id)
            clean_order = int(raw_order)

            if clean_dest_id <= 0:
                raise ValueError("El ID del destino debe ser un número positivo.")
            if clean_order <= 0:
                raise ValueError("El orden de visita debe ser un número positivo.")
            if clean_dest_id in seen_dest_ids:
                raise ValueError(
                    f"El destino con ID {clean_dest_id} está duplicado en el itinerario."
                )
            if clean_order in seen_orders:
                raise ValueError(
                    f"El orden de visita {clean_order} está duplicado en el itinerario."
                )

            dest = self.destination_dao.get_by_id(clean_dest_id)
            if dest is None:
                raise ValueError(f"No existe el destino con ID {clean_dest_id}.")
            if not dest.is_active:
                raise ValueError(
                    f"El destino '{dest.name}' (ID {clean_dest_id}) está retirado y no puede agregarse."
                )

            seen_dest_ids.add(clean_dest_id)
            seen_orders.add(clean_order)
            items.append(
                PackageDestinationItem(
                    destination_id=clean_dest_id,
                    visit_order=clean_order,
                )
            )

        package = TravelPackage(
            name=name,
            description=description,
            is_active=bool(is_active),
            destinations=items,
        )
        return self.package_dao.create_package(package)

    def schedule_departure(
        self,
        package_id: int,
        start_date: date | str,
        end_date: date | str,
        price: Decimal | int | float | str,
        total_slots: int,
    ) -> PackageDeparture:
        """Programa una nueva salida con cupos y precio (solo rol admin)."""
        self.auth_service.require_admin()

        clean_pkg_id = int(package_id)
        if clean_pkg_id <= 0:
            raise ValueError("El ID del paquete debe ser un número positivo.")

        clean_slots = int(total_slots)
        if clean_slots <= 0:
            raise ValueError("El total de cupos debe ser mayor que cero.")

        pkg = self.package_dao.get_package_by_id(clean_pkg_id)
        if pkg is None:
            raise ValueError(f"No existe el paquete con ID {clean_pkg_id}.")
        if not pkg.is_active:
            raise ValueError(
                f"El paquete '{pkg.name}' está inactivo; no se le pueden agregar salidas."
            )

        departure = PackageDeparture(
            package_id=clean_pkg_id,
            start_date=start_date,
            end_date=end_date,
            price=_to_decimal(price),
            total_slots=clean_slots,
            available_slots=clean_slots,
        )
        return self.package_dao.create_departure(departure)

    def list_packages(self, only_active: bool = True) -> List[TravelPackage]:
        return self.package_dao.list_packages(only_active=only_active)

    def get_package(self, package_id: int) -> Optional[TravelPackage]:
        clean_pkg_id = int(package_id)
        if clean_pkg_id <= 0:
            raise ValueError("El ID del paquete debe ser un número positivo.")
        return self.package_dao.get_package_by_id(clean_pkg_id)

    def list_departures(
        self, package_id: int, only_with_slots: bool = True
    ) -> List[PackageDeparture]:
        clean_pkg_id = int(package_id)
        if clean_pkg_id <= 0:
            raise ValueError("El ID del paquete debe ser un número positivo.")
        return self.package_dao.list_departures_by_package(
            package_id=clean_pkg_id,
            only_with_slots=only_with_slots,
        )