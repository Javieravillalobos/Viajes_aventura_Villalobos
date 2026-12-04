from datetime import datetime
from typing import List, Optional, Tuple
from mysql.connector import Error
from domain.trip_progress import TripProgress
from persistence.database import get_connection


class TripProgressDAO:
    """Acceso a datos para la tabla trip_progress."""

    def _row_to_progress(self, row: tuple) -> TripProgress:
        prog_id, passenger_id, updated_by, stage_name, status, updated_at = row
        dt = (
            updated_at
            if isinstance(updated_at, datetime)
            else datetime.fromisoformat(str(updated_at))
            if updated_at is not None
            else None
        )
        return TripProgress(
            id=prog_id,
            passenger_id=passenger_id,
            updated_by=updated_by,
            stage_name=stage_name,
            status=status,
            updated_at=dt,
        )

    def get_passenger_owner_and_reservation(
        self, passenger_id: int
    ) -> Optional[Tuple[int, int]]:
        """Retorna (reservation_id, user_id) si el pasajero existe, o None."""
        sql = """
            SELECT rp.reservation_id, r.user_id
            FROM reservation_passengers rp
            INNER JOIN reservations r ON r.id = rp.reservation_id
            WHERE rp.id = %s
        """
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, (int(passenger_id),))
            row = cursor.fetchone()
            return (int(row[0]), int(row[1])) if row else None
        except Error as exc:
            raise RuntimeError(
                f"Error al consultar propietario del pasajero: {exc}"
            ) from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def create(self, progress: TripProgress) -> TripProgress:
        progress.validate()
        sql = """
            INSERT INTO trip_progress
                (passenger_id, updated_by, stage_name, status)
            VALUES (%s, %s, %s, %s)
        """
        params = (
            progress.passenger_id,
            progress.updated_by,
            progress.stage_name,
            progress.status,
        )
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, params)
            conn.commit()
            progress.id = cursor.lastrowid
            return progress
        except Error as exc:
            if conn is not None:
                conn.rollback()
            if exc.errno == 1452:
                raise ValueError(
                    "El pasajero o el usuario que registra la actualización no existe en la BD."
                ) from exc
            raise RuntimeError(
                f"Error al registrar seguimiento del viaje: {exc}"
            ) from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def list_by_passenger(self, passenger_id: int) -> List[TripProgress]:
        sql = """
            SELECT id, passenger_id, updated_by, stage_name, status, updated_at
            FROM trip_progress
            WHERE passenger_id = %s
            ORDER BY updated_at ASC, id ASC
        """
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, (int(passenger_id),))
            rows = cursor.fetchall()
            return [self._row_to_progress(r) for r in rows]
        except Error as exc:
            raise RuntimeError(
                f"Error al listar seguimiento por pasajero: {exc}"
            ) from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def list_by_reservation(self, reservation_id: int) -> List[TripProgress]:
        sql = """
            SELECT tp.id, tp.passenger_id, tp.updated_by, tp.stage_name, tp.status, tp.updated_at
            FROM trip_progress tp
            INNER JOIN reservation_passengers rp ON rp.id = tp.passenger_id
            WHERE rp.reservation_id = %s
            ORDER BY tp.updated_at ASC, tp.id ASC
        """
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, (int(reservation_id),))
            rows = cursor.fetchall()
            return [self._row_to_progress(r) for r in rows]
        except Error as exc:
            raise RuntimeError(
                f"Error al listar seguimiento por reserva: {exc}"
            ) from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def get_by_id(self, progress_id: int) -> Optional[TripProgress]:
        sql = """
            SELECT id, passenger_id, updated_by, stage_name, status, updated_at
            FROM trip_progress
            WHERE id = %s
        """
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, (int(progress_id),))
            row = cursor.fetchone()
            return self._row_to_progress(row) if row else None
        except Error as exc:
            raise RuntimeError(
                f"Error al consultar seguimiento por ID: {exc}"
            ) from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()