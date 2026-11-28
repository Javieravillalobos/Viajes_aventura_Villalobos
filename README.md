# Viajes Aventura

Sistema de gestión para **Viajes Aventura** desarrollado en Python bajo una arquitectura por capas (**presentación**, **lógica de negocio**, **dominio** y **persistencia**), cubriendo el diseño integrado de los tres hitos funcionales (*Destinos*, *Paquetes* y *Reservas y viaje*) y la implementación reproducible del **CRUD de Destinos** con soporte dual para **MySQL/MariaDB** y **SQLite**.

---

## Hitos funcionales del sistema
1. **Hito 1 — Destinos confiables y reutilizables:** gestión de destinos (`Santiago`, `Buenos Aires`, `Mendoza`), reutilización en múltiples paquetes y retiro mediante baja lógica (`is_active = 0`) para conservar el historial de viajes y evitar conflictos de integridad referencial.
2. **Hito 2 — Paquetes turísticos realizables:** combinación de al menos dos destinos en un orden de visita definido, ofertados en distintas salidas/fechas con precios y cupos independientes.
3. **Hito 3 — Reservas y seguimiento del viaje:** reservas para uno o varios pasajeros validando cupos disponibles antes de confirmar, registro del avance por etapas del viaje con responsables y fechas, y consulta histórica por paquete, período y estado.

---

## Arquitectura por capas y estructura del proyecto
- **Presentación (`main.py`):** flujo ejecutable de comprobación del CRUD de Destinos, manejo de errores y persistencia al reiniciar.
- **Servicio / Negocio (`services/`):** coordinación de casos de uso, validaciones de flujo y reglas de retiro/actualización (`DestinationService` en `services/destination_service.py`).
- **Dominio (`domain/`):** entidades y reglas de validación intrínsecas (`Destination` en `domain/destination.py`).
- **Persistencia (`persistence/`):** conexión dual (`persistence/database.py`) y acceso a datos parametrizado para MySQL/MariaDB y SQLite (`DestinationDAO` en `persistence/destination_dao.py`).
- **Base de datos y documentación (`sql/`, `docs/`):** esquema SQL (`sql/`) y validación de las 10 preguntas del Sprint 2 (`docs/validacion_bd_sprint2.md`).

```text
Viajes_aventura_Villalobos/
├── domain/
│   └── destination.py
├── persistence/
│   ├── database.py
│   └── destination_dao.py
├── services/
│   └── destination_service.py
├── sql/
│   └── 01_schema_viajes_aventura.sql
├── docs/
│   └── validacion_bd_sprint2.md
├── .env.example
├── .gitignore
├── main.py
└── README.md