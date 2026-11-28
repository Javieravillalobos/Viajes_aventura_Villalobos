from decimal import Decimal
from services.destination_service import DestinationService


def print_destinations(service: DestinationService, title: str) -> None:
    print(f"\n--- {title} ---")
    items = service.list_destinations()
    if not items:
        print("No hay destinos registrados.")
        return
    for d in items:
        estado = "ACTIVO" if d.is_active else "RETIRADO"
        desc = d.description or "-"
        print(f"[{d.id}] {d.name} ({d.country}) | Costo base: {d.base_cost} | {estado} | Desc: {desc}")


def run_demo() -> None:
    service = DestinationService()

    print("=== 1. CREAR DESTINOS (HITO 1: SANTIAGO, BUENOS AIRES, MENDOZA) ===")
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

    print("\n=== 2. ACTUALIZAR Y RETIRAR UN DESTINO ===")
    targets = created if created else service.list_destinations()
    if targets:
        first = targets[0]
        assert first.id is not None
        updated = service.update_destination(
            destination_id=first.id,
            name=first.name,
            country=first.country,
            base_cost=first.base_cost + Decimal("15000.00"),
            description=f"{first.description or ''} [Costo actualizado]".strip(),
            is_active=first.is_active,
        )
        print(f"Actualizado ID {updated.id}: nuevo costo base = {updated.base_cost}")

    if len(targets) >= 3:
        mendoza = targets[2]
        assert mendoza.id is not None
        retired = service.retire_destination(mendoza.id)
        print(f"Retirado (baja lógica) ID {retired.id}: {retired.name} -> is_active={retired.is_active}")

    print_destinations(service, "LISTADO TRAS ACTUALIZAR Y RETIRAR")

    print("\n=== 3. COMPROBAR VALIDACIÓN DE ERRORES ===")
    try:
        service.create_destination("", "Chile", Decimal("-500.00"), "Inválido")
    except ValueError as exc:
        print(f"Error controlado correctamente: {exc}")


if __name__ == "__main__":
    run_demo()