from typing import List, Optional
from domain.trip_progress import TripProgress
from persistence.reservation_dao import ReservationDAO
from persistence.trip_progress_dao import TripProgressDAO
from services.auth_service import AuthService, PermissionDeniedError


def _require_positive_int(value: int, field_label: str) -> int:
    clean = int(value)
    if clean <= 0:
        raise ValueError(f"El {field_label} debe ser un número positivo.")
    return clean


class TripProgressService:
    """Reglas de negocio y control de acceso para el seguimiento operativo del viaje."""

    def __init__(
        self,
        progress_dao: Optional[TripProgressDAO] = None,
        reservation_dao: Optional[ReservationDAO] = None,
        auth_service: Optional[AuthService] = None,
    ) -> None:
        self.progress_dao = progress_dao or TripProgressDAO()
        self.reservation_dao = reservation_dao or ReservationDAO()
        self.auth_service = auth_service or AuthService()

    def update_stage(
        self,
        passenger_id: int,
        stage_name: str,
        status: str = "in_progress",
    ) -> TripProgress:
        """Registra una actualización de etapa para un pasajero (solo rol admin)."""
        admin = self.auth_service.require_admin()
        if admin.id is None:
            raise ValueError("El administrador autenticado no tiene un ID válido.")

        clean_pax_id = _require_positive_int(passenger_id, "ID del pasajero")
        info = self.progress_dao.get_passenger_owner_and_reservation(clean_pax_id)
        if info is None:
            raise ValueError(f"No existe el pasajero con ID {clean_pax_id}.")

        progress = TripProgress(
            passenger_id=clean_pax_id,
            updated_by=admin.id,
            stage_name=stage_name,
            status=status,
        )
        return self.progress_dao.create(progress)

    def list_by_passenger(self, passenger_id: int) -> List[TripProgress]:
        """Consulta el historial de un pasajero (admin o cliente dueño de la reserva)."""
        actor = self.auth_service.require_authenticated()
        clean_pax_id = _require_positive_int(passenger_id, "ID del pasajero")
        info = self.progress_dao.get_passenger_owner_and_reservation(clean_pax_id)
        if info is None:
            raise ValueError(f"No existe el pasajero con ID {clean_pax_id}.")

        _, owner_user_id = info
        if owner_user_id != actor.id and not actor.is_admin():
            raise PermissionDeniedError(
                "No tienes permiso para consultar el seguimiento de este pasajero."
            )
        return self.progress_dao.list_by_passenger(clean_pax_id)

    def list_by_reservation(self, reservation_id: int) -> List[TripProgress]:
        """Consulta el seguimiento de una reserva (admin o cliente dueño de la reserva)."""
        actor = self.auth_service.require_authenticated()
        clean_res_id = _require_positive_int(reservation_id, "ID de la reserva")
        reservation = self.reservation_dao.get_by_id(clean_res_id)
        if reservation is None:
            raise ValueError(f"No existe la reserva con ID {clean_res_id}.")

        if reservation.user_id != actor.id and not actor.is_admin():
            raise PermissionDeniedError(
                "No tienes permiso para consultar el seguimiento de esta reserva."
            )
        return self.progress_dao.list_by_reservation(clean_res_id)