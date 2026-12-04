from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from mysql.connector import Error
from domain.reservation import Reservation, ReservationPassenger
from persistence.database import get_connection


class ReservationDAO:
    """Acceso a datos para reservations y reservation_passengers."""

    def _get_passengers_for_reservation(
        self, cursor, reservation_id: int
    ) -> List[ReservationPassenger]:
        sql = """
            SELECT id, reservation_id, full_name, document_id
            FROM reservation_passengers
            WHERE reservation_id = %s
            ORDER BY id ASC
        """
        cursor.execute(sql, (reservation_id,))
        rows = cursor.fetchall()
        return [
            ReservationPassenger(
                id=pax_id,
                reservation_id=res_id,
                full_name=full_name,
                document_id=document_id,
            )
            for pax_id, res_id, full_name, document_id in rows
        ]

    def _row_to_reservation(self, cursor, row: tuple) -> Reservation:
        (
            res_id,
            user_id,
            departure_id,
            reservation_date,
            passenger_count,
            unit_price_frozen,
            total_paid,
            status,
        ) = row
        res_date = (
            reservation_date
            if isinstance(reservation_date, datetime)
            else datetime.fromisoformat(str(reservation_date))
            if reservation_date is not None
            else None
        )
        passengers = self._get_passengers_for_reservation(cursor, res_id)
        return Reservation(
            id=res_id,
            user_id=user_id,
            departure_id=departure_id,
            reservation_date=res_date,
            passenger_count=passenger_count,
            unit_price_frozen=Decimal(str(unit_price_frozen)),
            total_paid=Decimal(str(total_paid)),
            status=status,
            passengers=passengers,
        )

    def create(self, reservation: Reservation) -> Reservation:
        """Crea reserva, registra pasajeros y descuenta cupos en una sola transacción."""
        reservation.validate()
        if len(reservation.passengers) != reservation.passenger_count:
            raise ValueError(
                "Debes registrar exactamente tantos pasajeros como indica passenger_count."
            )
        if reservation.unit_price_frozen < Decimal("0") or reservation.total_paid < Decimal(
            "0"
        ):
            raise ValueError("Los montos de la reserva no pueden ser negativos.")

        sql_slots = """
            UPDATE package_departures
            SET available_slots = available_slots - %s
            WHERE id = %s AND available_slots >= %s
        """
        sql_res = """
            INSERT INTO reservations
                (user_id, departure_id, passenger_count, unit_price_frozen, total_paid, status)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        sql_pax = """
            INSERT INTO reservation_passengers
                (reservation_id, full_name, document_id)
            VALUES (%s, %s, %s)
        """

        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute(
                sql_slots,
                (
                    reservation.passenger_count,
                    reservation.departure_id,
                    reservation.passenger_count,
                ),
            )
            if cursor.rowcount == 0:
                raise ValueError(
                    "No hay cupos suficientes disponibles en la salida seleccionada o la salida no existe."
                )

            cursor.execute(
                sql_res,
                (
                    reservation.user_id,
                    reservation.departure_id,
                    reservation.passenger_count,
                    str(reservation.unit_price_frozen),
                    str(reservation.total_paid),
                    reservation.status,
                ),
            )
            reservation.id = cursor.lastrowid

            for pax in reservation.passengers:
                cursor.execute(
                    sql_pax,
                    (reservation.id, pax.full_name, pax.document_id),
                )
                pax.id = cursor.lastrowid
                pax.reservation_id = reservation.id

            conn.commit()
            return reservation
        except ValueError:
            if conn is not None:
                conn.rollback()
            raise
        except Error as exc:
            if conn is not None:
                conn.rollback()
            if exc.errno == 1452:
                raise ValueError(
                    "El usuario o la salida programada indicada no existe en la base de datos."
                ) from exc
            raise RuntimeError(f"Error al crear la reserva en BD: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def get_by_id(self, reservation_id: int) -> Optional[Reservation]:
        sql = """
            SELECT id, user_id, departure_id, reservation_date, passenger_count,
                   unit_price_frozen, total_paid, status
            FROM reservations
            WHERE id = %s
        """
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, (int(reservation_id),))
            row = cursor.fetchone()
            return self._row_to_reservation(cursor, row) if row else None
        except Error as exc:
            raise RuntimeError(f"Error al consultar la reserva por ID: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def list_by_user(self, user_id: int) -> List[Reservation]:
        sql = """
            SELECT id, user_id, departure_id, reservation_date, passenger_count,
                   unit_price_frozen, total_paid, status
            FROM reservations
            WHERE user_id = %s
            ORDER BY id DESC
        """
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, (int(user_id),))
            rows = cursor.fetchall()
            return [self._row_to_reservation(cursor, r) for r in rows]
        except Error as exc:
            raise RuntimeError(f"Error al listar reservas del usuario: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def list_all(self) -> List[Reservation]:
        sql = """
            SELECT id, user_id, departure_id, reservation_date, passenger_count,
                   unit_price_frozen, total_paid, status
            FROM reservations
            ORDER BY id DESC
        """
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql)
            rows = cursor.fetchall()
            return [self._row_to_reservation(cursor, r) for r in rows]
        except Error as exc:
            raise RuntimeError(f"Error al listar todas las reservas: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def cancel_reservation(self, reservation_id: int) -> bool:
        """Marca la reserva como cancelled y devuelve los cupos a package_departures."""
        sql_get = """
            SELECT departure_id, passenger_count, status
            FROM reservations
            WHERE id = %s
        """
        sql_cancel = "UPDATE reservations SET status = 'cancelled' WHERE id = %s"
        sql_restore_slots = """
            UPDATE package_departures
            SET available_slots = LEAST(total_slots, available_slots + %s)
            WHERE id = %s
        """

        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql_get, (int(reservation_id),))
            row = cursor.fetchone()
            if not row:
                return False

            departure_id, passenger_count, current_status = row
            if current_status == "cancelled":
                raise ValueError("La reserva ya está cancelada.")

            cursor.execute(sql_cancel, (int(reservation_id),))
            cancelled_rows = cursor.rowcount
            cursor.execute(sql_restore_slots, (passenger_count, departure_id))
            conn.commit()
            return cancelled_rows > 0
        except ValueError:
            if conn is not None:
                conn.rollback()
            raise
        except Error as exc:
            if conn is not None:
                conn.rollback()
            raise RuntimeError(f"Error al cancelar la reserva: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()