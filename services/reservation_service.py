from typing import List, Optional, Sequence, Tuple
from domain.reservation import Reservation, ReservationPassenger
from persistence.package_dao import PackageDAO
from persistence.reservation_dao import ReservationDAO
from services.auth_service import AuthService, PermissionDeniedError


class ReservationService:
    """Reglas de negocio para reservas de salidas y registro de pasajeros."""

    def __init__(
        self,
        reservation_dao: Optional[ReservationDAO] = None,
        package_dao: Optional[PackageDAO] = None,
        auth_service: Optional[AuthService] = None,
    ) -> None:
        self.reservation_dao = reservation_dao or ReservationDAO()
        self.package_dao = package_dao or PackageDAO()
        self.auth_service = auth_service or AuthService()

    def _validate_passengers_input(
        self, passengers_data: Sequence[Tuple[str, str]]
    ) -> List[ReservationPassenger]:
        if isinstance(passengers_data, (str, bytes)) or not hasattr(
            passengers_data, "__iter__"
        ):
            raise ValueError("Debes entregar una lista válida de pasajeros.")

        pax_list: List[ReservationPassenger] = []
        for item in passengers_data:
            if not isinstance(item, (tuple, list)) or len(item) != 2:
                raise ValueError(
                    "Cada pasajero debe incluir nombre completo y documento de identidad."
                )
            full_name, document_id = item
            pax_list.append(
                ReservationPassenger(full_name=full_name, document_id=document_id)
            )

        if not pax_list:
            raise ValueError(
                "Debes ingresar al menos un pasajero para realizar la reserva."
            )
        return pax_list

    def create_reservation(
        self,
        departure_id: int,
        passengers_data: Sequence[Tuple[str, str]],
        user_id: Optional[int] = None,
    ) -> Reservation:
        """Crea una reserva congelando el precio unitario y registrando pasajeros."""
        actor = self.auth_service.require_authenticated()

        target_user_id = int(user_id) if user_id is not None else actor.id
        if target_user_id is None:
            raise ValueError("El usuario autenticado no tiene un ID válido.")
        if target_user_id != actor.id and not actor.is_admin():
            raise PermissionDeniedError(
                "Solo un administrador puede crear reservas a nombre de otro usuario."
            )

        clean_departure_id = int(departure_id)
        departure = self.package_dao.get_departure_by_id(clean_departure_id)
        if departure is None:
            raise ValueError(
                f"No existe la salida programada con ID {clean_departure_id}."
            )

        departure_status = getattr(departure, "status", None)
        if departure_status is not None and str(departure_status).strip().lower() in (
            "cancelled",
            "cancelada",
            "inactive",
            "retirada",
            "closed",
        ):
            raise ValueError(
                "No es posible reservar cupos en una salida cancelada o no disponible."
            )

        pax_list = self._validate_passengers_input(passengers_data)
        passenger_count = len(pax_list)

        if departure.available_slots < passenger_count:
            raise ValueError(
                f"Cupos insuficientes: hay {departure.available_slots} disponibles y solicitas {passenger_count}."
            )

        unit_price_frozen = departure.price
        total_paid = unit_price_frozen * passenger_count

        reservation = Reservation(
            user_id=target_user_id,
            departure_id=clean_departure_id,
            passenger_count=passenger_count,
            unit_price_frozen=unit_price_frozen,
            total_paid=total_paid,
            status="confirmed",
            passengers=pax_list,
        )
        return self.reservation_dao.create(reservation)

    def list_my_reservations(self) -> List[Reservation]:
        actor = self.auth_service.require_authenticated()
        if actor.id is None:
            raise ValueError("El usuario autenticado no tiene un ID válido.")
        return self.reservation_dao.list_by_user(actor.id)

    def list_all_reservations(self) -> List[Reservation]:
        self.auth_service.require_admin()
        return self.reservation_dao.list_all()

    def get_reservation(self, reservation_id: int) -> Optional[Reservation]:
        actor = self.auth_service.require_authenticated()
        reservation = self.reservation_dao.get_by_id(int(reservation_id))
        if reservation is None:
            return None
        if reservation.user_id != actor.id and not actor.is_admin():
            raise PermissionDeniedError("No tienes permiso para ver esta reserva.")
        return reservation

    def cancel_reservation(self, reservation_id: int) -> bool:
        actor = self.auth_service.require_authenticated()
        clean_reservation_id = int(reservation_id)
        reservation = self.reservation_dao.get_by_id(clean_reservation_id)
        if reservation is None:
            raise ValueError(f"No existe la reserva con ID {clean_reservation_id}.")
        if reservation.user_id != actor.id and not actor.is_admin():
            raise PermissionDeniedError(
                "No tienes permiso para cancelar esta reserva."
            )
        if str(getattr(reservation, "status", "")).strip().lower() in (
            "cancelled",
            "cancelada",
        ):
            raise ValueError("La reserva ya se encuentra cancelada.")
        return self.reservation_dao.cancel_reservation(clean_reservation_id)