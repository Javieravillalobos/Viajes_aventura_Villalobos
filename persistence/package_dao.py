
from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional

from mysql.connector import Error

from domain.package import PackageDeparture, PackageDestinationItem, TravelPackage
from persistence.database import get_connection


class PackageDAO:
    """Acceso a datos para packages, packages_destinations y package_departures."""

    def _row_to_departure(self, row: tuple) -> PackageDeparture:
        dep_id, pkg_id, start_d, end_d, price, total_s, avail_s = row

        start_val = (
            start_d
            if isinstance(start_d, date)
            else date.fromisoformat(str(start_d))
        )
        end_val = (
            end_d
            if isinstance(end_d, date)
            else date.fromisoformat(str(end_d))
        )

        return PackageDeparture(
            id=dep_id,
            package_id=pkg_id,
            start_date=start_val,
            end_date=end_val,
            price=Decimal(str(price)),
            total_slots=total_s,
            available_slots=avail_s,
        )

    def create_package(self, package: TravelPackage) -> TravelPackage:
        package.validate()

        sql_pkg = """
            INSERT INTO packages (name, description, is_active)
            VALUES (%s, %s, %s)
        """
        sql_item = """
            INSERT INTO packages_destinations (package_id, destination_id, visit_order)
            VALUES (%s, %s, %s)
        """

        conn = None
        cursor = None

        try:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute(
                sql_pkg,
                (
                    package.name,
                    package.description,
                    1 if package.is_active else 0,
                ),
            )
            package.id = cursor.lastrowid

            for item in sorted(package.destinations, key=lambda x: x.visit_order):
                cursor.execute(
                    sql_item,
                    (package.id, item.destination_id, item.visit_order),
                )

            conn.commit()
            return package

        except Error as exc:
            if conn is not None:
                conn.rollback()

            if exc.errno == 1452:
                raise ValueError(
                    "Uno de los destinos indicados no existe en el catálogo."
                ) from exc

            if exc.errno == 1062:
                raise ValueError(
                    "Destino o posición duplicada dentro del paquete."
                ) from exc

            raise RuntimeError(f"Error al crear paquete en BD: {exc}") from exc

        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def get_package_by_id(self, package_id: int) -> Optional[TravelPackage]:
        clean_id = int(package_id)

        sql_pkg = """
            SELECT id, name, description, is_active
            FROM packages
            WHERE id = %s
        """
        sql_items = """
            SELECT destination_id, visit_order
            FROM packages_destinations
            WHERE package_id = %s
            ORDER BY visit_order ASC
        """

        conn = None
        cursor = None

        try:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute(sql_pkg, (clean_id,))
            row = cursor.fetchone()

            if not row:
                return None

            pkg_id, name, description, is_active = row

            cursor.execute(sql_items, (pkg_id,))
            items = [
                PackageDestinationItem(
                    destination_id=dest_id,
                    visit_order=visit_order,
                )
                for dest_id, visit_order in cursor.fetchall()
            ]

            return TravelPackage(
                id=pkg_id,
                name=name,
                description=description,
                is_active=bool(is_active),
                destinations=items,
            )

        except Error as exc:
            raise RuntimeError(
                f"Error al consultar paquete por ID: {exc}"
            ) from exc

        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def list_packages(self, only_active: bool = False) -> List[TravelPackage]:
        sql = """
            SELECT
                p.id,
                p.name,
                p.description,
                p.is_active,
                pd.destination_id,
                pd.visit_order
            FROM packages p
            LEFT JOIN packages_destinations pd ON pd.package_id = p.id
        """

        if only_active:
            sql += " WHERE p.is_active = 1"

        sql += " ORDER BY p.id ASC, pd.visit_order ASC"

        conn = None
        cursor = None

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql)
            rows = cursor.fetchall()

            # Primero se recopilan todos los datos de cada paquete.
            packages_data: Dict[int, dict] = {}

            for pkg_id, name, description, is_active, dest_id, visit_order in rows:
                if pkg_id not in packages_data:
                    packages_data[pkg_id] = {
                        "id": pkg_id,
                        "name": name,
                        "description": description,
                        "is_active": bool(is_active),
                        "destinations": [],
                    }

                if dest_id is not None and visit_order is not None:
                    packages_data[pkg_id]["destinations"].append(
                        PackageDestinationItem(
                            destination_id=dest_id,
                            visit_order=visit_order,
                        )
                    )

            # Después se crean los objetos con sus destinos completos.
            packages = [
                TravelPackage(
                    id=data["id"],
                    name=data["name"],
                    description=data["description"],
                    is_active=data["is_active"],
                    destinations=data["destinations"],
                )
                for data in packages_data.values()
            ]

            return packages

        except Error as exc:
            raise RuntimeError(f"Error al listar paquetes: {exc}") from exc

        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def create_departure(self, departure: PackageDeparture) -> PackageDeparture:
        departure.validate()

        if departure.price < Decimal("0"):
            raise ValueError("El precio de la salida no puede ser negativo.")

        sql = """
            INSERT INTO package_departures
                (package_id, start_date, end_date, price, total_slots, available_slots)
            VALUES (%s, %s, %s, %s, %s, %s)
        """

        params = (
            departure.package_id,
            departure.start_date.isoformat(),
            departure.end_date.isoformat(),
            str(departure.price),
            departure.total_slots,
            departure.available_slots,
        )

        conn = None
        cursor = None

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, params)
            conn.commit()

            departure.id = cursor.lastrowid
            return departure

        except Error as exc:
            if conn is not None:
                conn.rollback()

            if exc.errno == 1452:
                raise ValueError(
                    "El paquete asociado a la salida no existe."
                ) from exc

            raise RuntimeError(
                f"Error al crear salida programada: {exc}"
            ) from exc

        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def list_departures_by_package(
        self, package_id: int, only_with_slots: bool = False
    ) -> List[PackageDeparture]:
        clean_id = int(package_id)

        sql = """
            SELECT id, package_id, start_date, end_date, price, total_slots, available_slots
            FROM package_departures
            WHERE package_id = %s
        """

        params: list = [clean_id]

        if only_with_slots:
            sql += " AND available_slots > 0"

        sql += " ORDER BY start_date ASC, id ASC"

        conn = None
        cursor = None

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall()

            return [self._row_to_departure(row) for row in rows]

        except Error as exc:
            raise RuntimeError(
                f"Error al listar salidas del paquete: {exc}"
            ) from exc

        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def get_departure_by_id(self, departure_id: int) -> Optional[PackageDeparture]:
        clean_id = int(departure_id)

        sql = """
            SELECT id, package_id, start_date, end_date, price, total_slots, available_slots
            FROM package_departures
            WHERE id = %s
        """

        conn = None
        cursor = None

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, (clean_id,))
            row = cursor.fetchone()

            return self._row_to_departure(row) if row else None

        except Error as exc:
            raise RuntimeError(
                f"Error al consultar salida por ID: {exc}"
            ) from exc

        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()
