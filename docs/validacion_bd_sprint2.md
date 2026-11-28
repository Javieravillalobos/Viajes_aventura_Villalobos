# Validación de Base de Datos — Sprint 2 (Viajes Aventura)

## Escenario base de ejemplo (Tres hitos)
- **Destinos (`destinations`):**
  - `1`: Santiago (Chile) — activo (`is_active = 1`)
  - `2`: Buenos Aires (Argentina) — activo (`is_active = 1`)
  - `3`: Mendoza (Argentina) — retirado (`is_active = 0`)
- **Paquete (`packages`):**
  - `10`: "Cruce Andino Clásico" (combina al menos dos destinos con orden de visita).
- **Itinerario (`packages_destinations`):**
  - Paquete `10` -> Destino `1` (Santiago), orden `1`.
  - Paquete `10` -> Destino `3` (Mendoza), orden `2`.
- **Salidas (`package_departures`):**
  - Salida `101`: Paquete `10`, fecha `2026-12-10`, precio `280000`, cupo total `3`.
  - Salida `102`: Paquete `10`, fecha `2027-01-15`, precio `310000`, cupo total `10`.
- **Reservas y pasajeros (`reservations`, `reservation_passengers`):**
  - `Ana` (`users`) crea `Reserva 501` en `Salida 101` para `2` pasajeros (`confirmada`).
  - `Pedro` solicita `Reserva 502` en `Salida 101` para `2` pasajeros; como solo queda `1` cupo disponible (`3 - 2 = 1`), no se confirma.
  - Luego llega una solicitud para `1` pasajero (`Reserva 503`) en `Salida 101`, que toma el último cupo (`0` restantes).

---

## Bloque 1: Oferta y reservas

### 1. ¿Qué paquetes usan un destino que deja de ofrecerse?
- **Tablas involucradas:** `packages_destinations` y `packages` (filtrando por el `destination_id` retirado, con `is_active = 0` en `destinations`).
- **Regla y ejemplo:** Al retirar Mendoza (`id = 3`, `is_active = 0`), la consulta sobre `packages_destinations` unida con `packages` muestra que el `Paquete 10 ("Cruce Andino Clásico")` lo incluye en su recorrido. Retirar el destino impide ofrecerlo en nuevas altas sin borrar el itinerario ni el historial previo.

### 2. ¿Qué destinos incluye el paquete X y en qué orden se visitan?
- **Tablas involucradas:** `packages_destinations` unida con `destinations`, filtrada por `package_id` y ordenada ascendentemente por el campo de orden de visita.
- **Regla y ejemplo:** Para `Paquete 10`, ordenando por secuencia: `1º Santiago` -> `2º Mendoza`. Así se asegura el orden de recorrido y la regla de al menos dos destinos por paquete.

### 3. ¿El mismo paquete tiene cupos independientes para distintas fechas?
- **Tablas involucradas:** `package_departures` (una fila por salida/fecha) y `reservations` referenciando `package_departure_id`.
- **Regla y ejemplo:** `Paquete 10` tiene `Salida 101` (`2026-12-10`, `3` cupos) y `Salida 102` (`2027-01-15`, `10` cupos). Cada reserva apunta a `package_departure_id`, manteniendo cupos y precios separados por fecha.

### 4. ¿Quién realizó la reserva y qué personas viajarán?
- **Tablas involucradas:** `reservations` (`user_id` hacia `users` como cliente/titular que reserva) y `reservation_passengers` (`reservation_id` hacia `reservations` con los pasajeros del viaje).
- **Regla y ejemplo:** En `Reserva 501`, `users` identifica a `Ana` como quien realizó la reserva, y `reservation_passengers` registra a las `2` personas que viajarán (permitiendo reservas para uno o varios pasajeros).

### 5. ¿Cómo calculan los cupos disponibles antes de confirmar?
- **Tablas involucradas:** `package_departures` (capacidad/cupos de la salida) y `reservation_passengers` unida con `reservations` (reservas confirmadas/activas por `package_departure_id`).
- **Regla y ejemplo:**
  `cupos_disponibles = cupos_totales_salida - pasajeros_confirmados_salida`
  En `Salida 101` (`3` cupos): tras confirmar `2` pasajeros de `Ana`, queda `1` cupo. La solicitud de `Pedro` por `2` pasajeros no se confirma por falta de cupo (`2 > 1`), y la siguiente solicitud de `1` pasajero sí se confirma dejando `0` cupos disponibles.

---

## Bloque 2: Avance e historial

### 6. ¿Cuántos pasajeros están pendientes, viajando o con viaje finalizado?
- **Tablas involucradas:** `trip_progress` relacionada con `reservation_passengers` / `reservations` y `package_departures`.
- **Regla y ejemplo:** Se agrupan y cuentan los pasajeros (`COUNT`) según el estado de avance de su viaje (`pendiente`, `viajando`, `finalizado`) para obtener el total por estado.

### 7. ¿Qué etapas completó una persona y cuál está cursando?
- **Tablas involucradas:** `trip_progress` vinculada a `reservation_passengers` y a las etapas/tramos del itinerario (`packages_destinations`).
- **Regla y ejemplo:** Consultando los registros de avance de un pasajero ordenados por etapa, se distinguen las etapas ya completadas de la etapa actual en curso.

### 8. ¿Cada reserva conserva avances, fechas y responsables propios?
- **Tablas involucradas:** `trip_progress` asociada a la reserva/pasajero, con marcas de fecha (`updated_at`) y responsable (`updated_by` / usuario administrador).
- **Regla y ejemplo:** Cada registro de avance guarda su propia fecha y responsable vinculado a esa reserva/pasajero, sin sobrescribir otras reservas ni otras salidas.

### 9. ¿Cuántas personas usaron el paquete X durante un período?
- **Tablas involucradas:** `reservation_passengers`, `reservations`, `package_departures` y `packages`.
- **Regla y ejemplo:** Se filtran reservas válidas/confirmadas del paquete (`package_id = 10`) cuyas fechas de salida/viaje caigan dentro del período consultado y se cuenta el total de pasajeros (`COUNT`).

### 10. ¿Pueden recuperar el precio y el itinerario de una reserva anterior?
- **Tablas involucradas:** `reservations` / `package_departures` y `packages_destinations` unida con `destinations`.
- **Regla y ejemplo:** A través de `reservation_id` -> `package_departure_id` -> `package_id` se recuperan la salida contratada, su precio y el itinerario asociado, preservando la información histórica aunque luego se modifique el costo base o se retire un destino.