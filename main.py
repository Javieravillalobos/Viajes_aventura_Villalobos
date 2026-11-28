from decimal import Decimal, InvalidOperation
from services.destination_service import DestinationService


def print_destinations(service: DestinationService, title: str = "DESTINOS REGISTRADOS") -> None:
    print(f"\n--- {title} ---")
    items = service.list_destinations()
    if not items:
        print("No hay destinos registrados.")
        return
    for d in items:
        estado = "ACTIVO" if d.is_active else "RETIRADO"
        desc = d.description or "-"
        print(f"[{d.id}] {d.name} ({d.country}) | Costo base: {d.base_cost} | {estado} | Desc: {desc}")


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
        raise ValueError("El ID ingresado debe ser un número entero.") from exc


def option_list(service: DestinationService) -> None:
    print_destinations(service, "LISTADO DE DESTINOS")


def option_create(service: DestinationService) -> None:
    print("\n--- CREAR DESTINO ---")
    name = input("Nombre: ").strip()
    country = input("País: ").strip()
    base_cost = _read_decimal("Costo base: ")
    description_raw = input("Descripción (opcional): ").strip()
    description = description_raw if description_raw else None

    created = service.create_destination(name, country, base_cost, description)
    print(f"Destino creado con ID {created.id}: {created.name} ({created.country}) - Costo base: {created.base_cost}")


def option_update(service: DestinationService) -> None:
    print("\n--- ACTUALIZAR DESTINO ---")
    print_destinations(service, "DESTINOS DISPONIBLES")
    dest_id = _read_int("ID del destino a actualizar: ")
    current = service.get_destination(dest_id)

    print(f"Editando [{current.id}] {current.name} ({current.country}) — deja vacío para mantener el valor actual.")
    name_in = input(f"Nuevo nombre [{current.name}]: ").strip()
    country_in = input(f"Nuevo país [{current.country}]: ").strip()
    cost_in = input(f"Nuevo costo base [{current.base_cost}]: ").strip()
    desc_in = input(f"Nueva descripción [{current.description or '-'}]: ").strip()

    name = name_in if name_in else current.name
    country = country_in if country_in else current.country
    base_cost = _read_decimal(f"Nuevo costo base [{current.base_cost}]: ") if cost_in and False else (
        Decimal(cost_in.replace(",", ".")) if cost_in else current.base_cost
    )
    description = desc_in if desc_in != "" else current.description

    updated = service.update_destination(
        destination_id=current.id,
        name=name,
        country=country,
        base_cost=base_cost,
        description=description,
        is_active=current.is_active,
    )
    print(f"Destino actualizado [{updated.id}]: {updated.name} ({updated.country}) | Costo base: {updated.base_cost}")


def option_retire(service: DestinationService) -> None:
    print("\n--- RETIRAR DESTINO (BAJA LÓGICA) ---")
    print_destinations(service, "DESTINOS DISPONIBLES")
    dest_id = _read_int("ID del destino a retirar: ")
    retired = service.retire_destination(dest_id)
    print(f"Destino retirado [{retired.id}]: {retired.name} -> is_active={retired.is_active}")


def option_test_error(service: DestinationService) -> None:
    print("\n--- COMPROBAR VALIDACIÓN DE ERRORES ---")
    try:
        service.create_destination("", "Chile", Decimal("-500.00"), "Inválido")
    except ValueError as exc:
        print(f"Error controlado correctamente: {exc}")


def run_demo() -> None:
    service = DestinationService()

    print("\n=== DEMO AUTOMÁTICA (HITO 1: SANTIAGO, BUENOS AIRES, MENDOZA) ===")
    sample_data = [
        ("Santiago", "Chile", "120000.00", "Capital chilena, punto de partida cordillerano"),
        ("Buenos Aires", "Argentina", "185000.00", "Circuito urbano y cultural"),
        ("Mendoza", "Argentina", "150000.00", "Ruta del vino y alta montaña"),
    ]

    existing_names = {d.name.lower() for d in service.list_destinations()}
    created = []
    for name, country, cost, desc in sample_data:
        if name.lower() not in existing_names:
            dest = service.create_destination(name, country, Decimal(cost), desc)
            created.append(dest)
            print(f"Creado: ID {dest.id} -> {dest.name} ({dest.country})")
        else:
            print(f"Omitido (ya existe): {name}")

    print_destinations(service, "LISTADO TRAS CREAR")

    if created:
        first = created[0]
        assert first.id is not None
        updated = service.update_destination(
            destination_id=first.id,
            name=first.name,
            country=first.country,
            base_cost=first.base_cost + Decimal("15000.00"),
            description=first.description,
            is_active=first.is_active,
        )
        print(f"\nActualizado ID {updated.id}: nuevo costo base = {updated.base_cost}")

    if len(created) >= 3:
        mendoza = created[2]
        assert mendoza.id is not None
        retired = service.retire_destination(mendoza.id)
        print(f"Retirado (baja lógica) ID {retired.id}: {retired.name} -> is_active={retired.is_active}")

    print_destinations(service, "LISTADO FINAL DE DEMO")


def show_menu() -> None:
    service = DestinationService()

    while True:
        print("\n===============================")
        print("  VIAJES AVENTURA — DESTINOS")
        print("===============================")
        print("1. Listar destinos")
        print("2. Crear destino")
        print("3. Actualizar destino")
        print("4. Retirar destino")
        print("5. Probar validación de error")
        print("6. Ejecutar demo automática")
        print("0. Salir")

        choice = input("Selecciona una opción: ").strip()

        try:
            if choice == "1":
                option_list(service)
            elif choice == "2":
                option_create(service)
            elif choice == "3":
                option_update(service)
            elif choice == "4":
                option_retire(service)
            elif choice == "5":
                option_test_error(service)
            elif choice == "6":
                run_demo()
            elif choice == "0":
                print("Saliendo del sistema. ¡Hasta luego!")
                break
            else:
                print("Opción no válida. Intenta nuevamente.")
        except (ValueError, KeyError, LookupError) as exc:
            print(f"Error controlado: {exc}")
        except Exception as exc:
            print(f"Ocurrió un error inesperado: {exc}")


if __name__ == "__main__":
    show_menu()