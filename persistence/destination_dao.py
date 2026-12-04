from decimal import Decimal
from typing import List, Optional
from mysql.connector import Error
from domain.destination import Destination
from persistence.database import get_connection


class DestinationDAO:
    """Acceso a datos CRUD para la tabla destinations en MySQL/MariaDB."""

    def _row_to_destination(self, row: tuple) -> Destination:
        dest_id, name, country, description, base_cost, is_active = row
        return Destination(
            id=dest_id,
            name=name,
            country=country,
            description=description,
            base_cost=Decimal(str(base_cost)),
            is_active=bool(is_active),
        )

    def create(self, destination: Destination) -> Destination:
        destination.validate()
        if destination.base_cost < Decimal("0"):
            raise ValueError("El costo base del destino no puede ser negativo.")

        sql = """
            INSERT INTO destinations (name, country, description, base_cost, is_active)
            VALUES (%s, %s, %s, %s, %s)
        """
        params = (
            destination.name,
            destination.country,
            destination.description,
            str(destination.base_cost),
            1 if destination.is_active else 0,
        )
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, params)
            conn.commit()
            destination.id = cursor.lastrowid
            return destination
        except Error as exc:
            if conn is not None:
                conn.rollback()
            raise RuntimeError(f"Error al crear el destino en BD: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def get_by_id(self, destination_id: int) -> Optional[Destination]:
        sql = """
            SELECT id, name, country, description, base_cost, is_active
            FROM destinations
            WHERE id = %s
        """
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, (int(destination_id),))
            row = cursor.fetchone()
            return self._row_to_destination(row) if row else None
        except Error as exc:
            raise RuntimeError(f"Error al consultar el destino por ID: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def list_all(self, only_active: bool = False) -> List[Destination]:
        sql = """
            SELECT id, name, country, description, base_cost, is_active
            FROM destinations
        """
        params: tuple = ()
        if only_active:
            sql += " WHERE is_active = 1"
        sql += " ORDER BY id ASC"

        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            return [self._row_to_destination(r) for r in rows]
        except Error as exc:
            raise RuntimeError(f"Error al listar destinos: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def update(self, destination: Destination) -> bool:
        if destination.id is None:
            raise ValueError("El destino debe tener un ID para actualizarse.")
        destination.validate()
        if destination.base_cost < Decimal("0"):
            raise ValueError("El costo base del destino no puede ser negativo.")

        sql = """
            UPDATE destinations
            SET name = %s,
                country = %s,
                description = %s,
                base_cost = %s,
                is_active = %s
            WHERE id = %s
        """
        params = (
            destination.name,
            destination.country,
            destination.description,
            str(destination.base_cost),
            1 if destination.is_active else 0,
            int(destination.id),
        )
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, params)
            conn.commit()
            return cursor.rowcount > 0
        except Error as exc:
            if conn is not None:
                conn.rollback()
            raise RuntimeError(f"Error al actualizar el destino: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def retire(self, destination_id: int) -> bool:
        """Retira el destino (is_active = 0) conservando el historial."""
        sql = "UPDATE destinations SET is_active = 0 WHERE id = %s"
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, (int(destination_id),))
            conn.commit()
            return cursor.rowcount > 0
        except Error as exc:
            if conn is not None:
                conn.rollback()
            raise RuntimeError(f"Error al retirar el destino: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def delete(self, destination_id: int) -> bool:
        """Elimina físicamente un destino si no tiene dependencias que lo impidan."""
        sql = "DELETE FROM destinations WHERE id = %s"
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, (int(destination_id),))
            conn.commit()
            return cursor.rowcount > 0
        except Error as exc:
            if conn is not None:
                conn.rollback()
            if exc.errno == 1451:
                raise ValueError(
                    "No se puede eliminar el destino porque está asociado a paquetes o viajes; retíralo para conservar el historial."
                ) from exc
            raise RuntimeError(f"Error al eliminar el destino: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()