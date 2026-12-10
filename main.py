from decimal import Decimal, InvalidOperation
from typing import List, Tuple
from services.auth_service import AuthService, MIN_PASSWORD_LENGTH, PermissionDeniedError
from services.destination_service import DestinationService
from services.package_service import PackageService
from services.reservation_service import ReservationService
from services.trip_progress_service import TripProgressService


def _read_decimal(prompt: str) -> Decimal:
    raw = input(prompt).strip().replace(",", ".")
    try:
        return Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError("El monto ingresado no es un número válido.") from exc


def _read_int(prompt: str) -> int:
    raw = input(prompt).strip()
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError("El valor ingresado debe ser un número entero.") from exc


def print_session_banner(auth: AuthService) -> None:
    if auth.current_user is None:
        print("Sesión actual: INVITADO (sin iniciar sesión)")
    else:
        u = auth.current_user
        print(
            f"Sesión actual: {u.full_name} <{u.email}> | Rol: {u.role.upper()} (ID: {u.id})"
        )


# --- 1. SESIÓN Y USUARIOS ---


def option_login(auth: AuthService) -> None:
    print("\n--- INICIAR SESIÓN ---")
    email = input("Correo: ").strip()
    password = input("Contraseña: ").strip()
    user = auth.login(email, password)
    print(f"Bienvenido/a, {user.full_name} (rol: {user.role}).")


def option_register_client(auth: AuthService) -> None:
    print("\n--- REGISTRAR NUEVO CLIENTE ---")
    full_name = input("Nombre completo: ").strip()
    email = input("Correo: ").strip()
    password = input(f"Contraseña (mín. {MIN_PASSWORD_LENGTH} caracteres): ").strip()
    user = auth.register_client(email=email, full_name=full_name, password=password)
    print(f"Cliente registrado con ID {user.id}: {user.full_name} ({user.email})")


def option_create_admin_for_testing(auth: AuthService) -> None:
    """Configura el primer administrador mediante token de bootstrap."""
    print("\n--- CONFIGURAR ADMINISTRADOR INICIAL ---")
    token = input("Token de configuración inicial: ").strip()
    full_name = input("Nombre completo admin: ").strip()
    email = input("Correo admin: ").strip()
    password = input(f"Contraseña (mín. {MIN_PASSWORD_LENGTH} caracteres): ").strip()
    admin = auth.bootstrap_first_admin(
        email=email, full_name=full_name, password=password, bootstrap_token=token
    )
    auth.login(email, password)
    print(f"Administrador inicial creado e iniciado sesión (ID {admin.id}).")


def option_logout(auth: AuthService) -> None:
    auth.logout()
    print("Sesión cerrada.")


# --- 2. DESTINOS ---


def print_destinations(
    dest_service: DestinationService, title: str = "DESTINOS"
) -> None:
    print(f"\n--- {title} ---")
    items = dest_service.list_destinations()
    if not items:
        print("No hay destinos registrados.")
        return
    for d in items:
        estado = "ACTIVO" if d.is_active else "RETIRADO"
        desc = d.description or "-"
        print(
            f"[{d.id}] {d.name} ({d.country}) | Costo base: {d.base_cost} | {estado} | Desc: {desc}"
        )


def option_create_destination(dest_service: DestinationService) -> None:
    print("\n--- CREAR DESTINO (ADMIN) ---")
    name = input("Nombre: ").strip()
    country = input("País: ").strip()
    base_cost = _read_decimal("Costo base: ")
    desc_raw = input("Descripción (opcional): ").strip()
    created = dest_service.create_destination(
        name=name,
        country=country,
        base_cost=base_cost,
        description=desc_raw if desc_raw else None,
    )
    print(f"Destino creado con ID {created.id}: {created.name} ({created.country})")


def option_update_destination(dest_service: DestinationService) -> None:
    print("\n--- ACTUALIZAR DESTINO (ADMIN) ---")
    print_destinations(dest_service, "DESTINOS DISPONIBLES")
    dest_id = _read_int("ID del destino a actualizar: ")
    current = dest_service.get_destination(dest_id)
    if current is None or current.id is None:
        print("No existe un destino con ese ID.")
        return

    name_in = input(f"Nuevo nombre [{current.name}]: ").strip()
    country_in = input(f"Nuevo país [{current.country}]: ").strip()
    cost_in = input(f"Nuevo costo base [{current.base_cost}]: ").strip()
    desc_in = input(f"Nueva descripción [{current.description or '-'}]: ").strip()

    updated = dest_service.update_destination(
        destination_id=current.id,
        name=name_in if name_in else current.name,
        country=country_in if country_in else current.country,
        base_cost=Decimal(cost_in.replace(",", ".")) if cost_in else current.base_cost,
        description=desc_in if desc_in != "" else current.description,
        is_active=current.is_active,
    )
    print(
        f"Destino actualizado [{updated.id}]: {updated.name} | Costo base: {updated.base_cost}"
    )


def option_retire_destination(dest_service: DestinationService) -> None:
    print("\n--- RETIRAR DESTINO (ADMIN) ---")
    print_destinations(dest_service, "DESTINOS DISPONIBLES")
    dest_id = _read_int("ID del destino a retirar: ")
    retired = dest_service.retire_destination(dest_id)
    print(
        f"Destino retirado [{retired.id}]: {retired.name} -> is_active={retired.is_active}"
    )


# --- 3. PAQUETES Y SALIDAS ---


def option_create_package(
    dest_service: DestinationService, pkg_service: PackageService
) -> None:
    print("\n--- CREAR PAQUETE CON ITINERARIO (ADMIN) ---")
    print_destinations(dest_service, "DESTINOS DISPONIBLES")
    name = input("Nombre del paquete: ").strip()
    desc_raw = input("Descripción (opcional): ").strip()
    count = _read_int("¿Cuántos destinos tendrá el paquete?: ")

    items: List[Tuple[int, int]] = []
    for idx in range(count):
        dest_id = _read_int(f"ID destino #{idx + 1}: ")
        visit_order = _read_int(f"Orden de visita para destino {dest_id}: ")
        items.append((dest_id, visit_order))

    pkg = pkg_service.create_package(
        name=name,
        destinations_with_order=items,
        description=desc_raw if desc_raw else None,
    )
    print(
        f"Paquete creado con ID {pkg.id}: {pkg.name} ({len(pkg.destinations)} destinos)"
    )


def option_schedule_departure(pkg_service: PackageService) -> None:
    print("\n--- PROGRAMAR SALIDA (ADMIN) ---")
    option_list_packages_and_departures(pkg_service)
    pkg_id = _read_int("ID del paquete: ")
    start_date = input("Fecha inicio (YYYY-MM-DD): ").strip()
    end_date = input("Fecha término (YYYY-MM-DD): ").strip()
    price = _read_decimal("Precio por pasajero: ")
    total_slots = _read_int("Total de cupos: ")

    dep = pkg_service.schedule_departure(
        package_id=pkg_id,
        start_date=start_date,
        end_date=end_date,
        price=price,
        total_slots=total_slots,
    )
    print(
        f"Salida creada con ID {dep.id} para paquete {dep.package_id}: "
        f"{dep.start_date} al {dep.end_date} | Precio: {dep.price} | Cupos: {dep.available_slots}/{dep.total_slots}"
    )


def option_list_packages_and_departures(pkg_service: PackageService) -> None:
    print("\n--- PAQUETES Y SALIDAS PROGRAMADAS ---")
    packages = pkg_service.list_packages(only_active=True)
    if not packages:
        print("No hay paquetes activos disponibles.")
        return

    for pkg in packages:
        estado = "ACTIVO" if pkg.is_active else "INACTIVO"
        ruta = (
            " -> ".join(
                f"Dest#{it.destination_id}(ord {it.visit_order})"
                for it in pkg.destinations
            )
            or "Sin destinos"
        )
        print(f"\n[Paquete {pkg.id}] {pkg.name} ({estado}) | Ruta: {ruta}")
        deps = pkg_service.list_departures(pkg.id, only_with_slots=True)
        if not deps:
            print("   Sin salidas con cupos disponibles.")
        for dep in deps:
            print(
                f"   -> [Salida {dep.id}] {dep.start_date} a {dep.end_date} | "
                f"Precio: {dep.price} | Cupos disponibles: {dep.available_slots}/{dep.total_slots}"
            )


# --- 4. RESERVAS Y PASAJEROS ---


def option_create_reservation(
    pkg_service: PackageService, res_service: ReservationService
) -> None:
    print("\n--- CREAR RESERVA ---")
    option_list_packages_and_departures(pkg_service)
    departure_id = _read_int("ID de la salida a reservar: ")
    pax_count = _read_int("Cantidad de pasajeros: ")

    passengers: List[Tuple[str, str]] = []
    for i in range(pax_count):
        full_name = input(f"Nombre completo pasajero #{i + 1}: ").strip()
        document_id = input(f"Documento/RUT pasajero #{i + 1}: ").strip()
        passengers.append((full_name, document_id))

    res = res_service.create_reservation(
        departure_id=departure_id, passengers_data=passengers
    )
    print(
        f"\nReserva creada con ID {res.id} | Estado: {res.status} | "
        f"Unitario congelado: {res.unit_price_frozen} | Total: {res.total_paid}"
    )
    for pax in res.passengers:
        print(f"   Pasajero ID {pax.id}: {pax.full_name} ({pax.document_id})")


def _print_reservations(items) -> None:
    if not items:
        print("No hay reservas para mostrar.")
        return
    for r in items:
        print(
            f"[Reserva {r.id}] Usuario: {r.user_id} | Salida: {r.departure_id} | "
            f"Estado: {r.status.upper()} | Pax: {r.passenger_count} | "
            f"Unitario: {r.unit_price_frozen} | Total: {r.total_paid}"
        )
        for pax in r.passengers:
            print(f"   - [Pasajero ID {pax.id}] {pax.full_name} ({pax.document_id})")


def option_list_my_reservations(res_service: ReservationService) -> None:
    print("\n--- MIS RESERVAS ---")
    _print_reservations(res_service.list_my_reservations())


def option_list_all_reservations(res_service: ReservationService) -> None:
    print("\n--- TODAS LAS RESERVAS (ADMIN) ---")
    _print_reservations(res_service.list_all_reservations())


def option_cancel_reservation(res_service: ReservationService) -> None:
    print("\n--- CANCELAR RESERVA ---")
    res_id = _read_int("ID de la reserva a cancelar: ")
    ok = res_service.cancel_reservation(res_id)
    print(
        "Reserva cancelada y cupos devueltos."
        if ok
        else "No se pudo cancelar la reserva."
    )


# --- 5. SEGUIMIENTO DEL VIAJE ---


def option_update_trip_stage(progress_service: TripProgressService) -> None:
    print("\n--- REGISTRAR AVANCE DE VIAJE (ADMIN) ---")
    passenger_id = _read_int("ID del pasajero (reservation_passengers.id): ")
    stage_name = input(
        "Nombre de la etapa (ej. Check-in, Traslado, Excursión): "
    ).strip()
    status = input(
        "Estado [pending / in_progress / completed / incident]: "
    ).strip().lower()
    prog = progress_service.update_stage(
        passenger_id=passenger_id,
        stage_name=stage_name,
        status=status,
    )
    print(
        f"Seguimiento registrado (ID {prog.id}): Pasajero {prog.passenger_id} -> "
        f"{prog.stage_name} [{prog.status}]"
    )


def option_view_trip_progress_by_reservation(
    progress_service: TripProgressService,
) -> None:
    print("\n--- CONSULTAR SEGUIMIENTO POR RESERVA ---")
    res_id = _read_int("ID de la reserva: ")
    items = progress_service.list_by_reservation(res_id)
    if not items:
        print("No hay registros de seguimiento para esta reserva.")
        return
    for p in items:
        print(
            f"[{p.id}] Pasajero {p.passenger_id} | Etapa: {p.stage_name} | "
            f"Estado: {p.status.upper()} | Actualizado: {p.updated_at}"
        )


# --- 6. PRUEBA RÁPIDA INTEGRAL ---


def option_run_smoke_check(
    auth: AuthService,
    dest_service: DestinationService,
    pkg_service: PackageService,
    res_service: ReservationService,
    progress_service: TripProgressService,
) -> None:
    """Verifica conexión y lectura de las capas principales sin alterar datos si ya existen."""
    print("\n--- PRUEBA RÁPIDA DE CAPAS Y CONEXIÓN ---")
    dests = dest_service.list_destinations()
    pkgs = pkg_service.list_packages(only_active=False)
    print(f"Destinos en BD: {len(dests)} | Paquetes en BD: {len(pkgs)}")
    if auth.current_user is not None:
        if auth.current_user.is_admin():
            print(
                f"Reservas totales en BD: {len(res_service.list_all_reservations())}"
            )
        else:
            print(f"Mis reservas en BD: {len(res_service.list_my_reservations())}")
    else:
        print(
            "Inicia sesión (opción 1 o 3) para probar operaciones protegidas por rol."
        )


def show_menu() -> None:
    auth = AuthService()
    dest_service = DestinationService(auth_service=auth)
    pkg_service = PackageService(auth_service=auth)
    res_service = ReservationService(auth_service=auth)
    progress_service = TripProgressService(auth_service=auth)

    while True:
        print("\n==============================================")
        print("      VIAJES AVENTURA — SISTEMA DE GESTIÓN")
        print("==============================================")
        print_session_banner(auth)
        print("----------------------------------------------")
        print("[Sesión]")
        print("  1. Iniciar sesión")
        print("  2. Registrar cliente")
        print("  3. Configurar primer ADMIN (requiere token .env)")
        print("  4. Cerrar sesión")
        print("[Destinos]")
        print("  5. Listar destinos")
        print("  6. Crear destino (admin)")
        print("  7. Actualizar destino (admin)")
        print("  8. Retirar destino (admin)")
        print("[Paquetes y Salidas]")
        print("  9. Listar paquetes y salidas")
        print(" 10. Crear paquete con itinerario (admin)")
        print(" 11. Programar salida (admin)")
        print("[Reservas y Pasajeros]")
        print(" 12. Crear reserva")
        print(" 13. Ver mis reservas")
        print(" 14. Ver todas las reservas (admin)")
        print(" 15. Cancelar reserva")
        print("[Seguimiento del Viaje]")
        print(" 16. Registrar etapa de pasajero (admin)")
        print(" 17. Ver seguimiento de una reserva")
        print("[General]")
        print(" 18. Prueba rápida de capas y conexión")
        print("  0. Salir")

        choice = input("Selecciona una opción: ").strip()

        try:
            if choice == "1":
                option_login(auth)
            elif choice == "2":
                option_register_client(auth)
            elif choice == "3":
                option_create_admin_for_testing(auth)
            elif choice == "4":
                option_logout(auth)
            elif choice == "5":
                print_destinations(dest_service, "LISTADO DE DESTINOS")
            elif choice == "6":
                option_create_destination(dest_service)
            elif choice == "7":
                option_update_destination(dest_service)
            elif choice == "8":
                option_retire_destination(dest_service)
            elif choice == "9":
                option_list_packages_and_departures(pkg_service)
            elif choice == "10":
                option_create_package(dest_service, pkg_service)
            elif choice == "11":
                option_schedule_departure(pkg_service)
            elif choice == "12":
                option_create_reservation(pkg_service, res_service)
            elif choice == "13":
                option_list_my_reservations(res_service)
            elif choice == "14":
                option_list_all_reservations(res_service)
            elif choice == "15":
                option_cancel_reservation(res_service)
            elif choice == "16":
                option_update_trip_stage(progress_service)
            elif choice == "17":
                option_view_trip_progress_by_reservation(progress_service)
            elif choice == "18":
                option_run_smoke_check(
                    auth, dest_service, pkg_service, res_service, progress_service
                )
            elif choice == "0":
                print("Saliendo del sistema. ¡Éxito con la entrega!")
                break
            else:
                print("Opción no válida. Intenta nuevamente.")
        except PermissionDeniedError as exc:
            print(f"Permiso denegado: {exc}")
        except (ValueError, KeyError, LookupError) as exc:
            print(f"Error controlado: {exc}")
        except Exception as exc:
            print(f"Ocurrió un error inesperado: {exc}")


if __name__ == "__main__":
    show_menu()