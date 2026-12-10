# Requerimientos del sistema – Viajes Aventura

## 1. Requerimientos funcionales

| ID | Requerimiento | Descripción | Prioridad | Criterio de aceptación |
|---|---|---|---|---|
| RF-01 | Registro de clientes | El visitante puede crear una cuenta de cliente con nombre, correo y contraseña. | Alta | El usuario queda almacenado con rol `client`; un correo duplicado es rechazado. |
| RF-02 | Autenticación y cierre de sesión | El usuario puede iniciar y cerrar sesión mediante sus credenciales. | Alta | Las credenciales incorrectas son rechazadas y no se crea una sesión. |
| RF-03 | Gestión de destinos | El administrador puede crear, consultar, modificar y retirar destinos. | Alta | Los cambios quedan persistidos; el retiro lógico conserva las referencias históricas. |
| RF-04 | Gestión de paquetes | El administrador puede crear paquetes con itinerario ordenado de al menos dos destinos activos. | Alta | El sistema rechaza paquetes con menos de dos destinos, destinos repetidos o destinos inactivos. |
| RF-05 | Programación de salidas | El administrador puede asociar fechas, precio y cantidad de cupos a un paquete activo. | Alta | Se rechazan fechas incoherentes, precios no positivos y cupos no positivos. |
| RF-06 | Consulta de disponibilidad | El usuario puede consultar paquetes activos y salidas con cupos disponibles. | Alta | El listado de oferta no presenta salidas sin cupos disponibles. |
| RF-07 | Registro de reservas | Un usuario autenticado puede reservar una salida para uno o más pasajeros. | Alta | Se valida la disponibilidad y se registra la reserva junto con sus pasajeros en una transacción. |
| RF-08 | Historial de reservas | El cliente puede consultar sus reservas; el administrador puede consultar todas. | Alta | El cliente solo visualiza sus propias reservas. |
| RF-09 | Cancelación de reservas | El titular o un administrador puede cancelar una reserva. | Media | La reserva cambia a estado cancelado y se restituyen los cupos una sola vez. |
| RF-10 | Seguimiento del viaje | El administrador puede registrar etapas y el usuario autorizado consultar el seguimiento de su reserva. | Media | Cada etapa queda asociada al pasajero y al administrador que la registró. |
| RF-11 | Administración de roles | El primer administrador se configura mediante token de inicialización; solo administradores pueden asignar roles posteriormente. | Alta | El alta inicial se bloquea cuando ya existe un administrador y exige token válido. |

## 2. Requerimientos no funcionales

| ID | Requerimiento | Descripción | Prioridad | Criterio de aceptación |
|---|---|---|---|---|
| RNF-01 | Protección de credenciales | Las contraseñas se almacenan como hash PBKDF2-HMAC-SHA256 con salt aleatorio. | Alta | La base de datos no contiene contraseñas en texto plano. |
| RNF-02 | Control de acceso | Las operaciones administrativas requieren rol `admin`; las operaciones privadas requieren sesión. | Alta | Un cliente o visitante no puede ejecutar operaciones administrativas ni consultar reservas ajenas. |
| RNF-03 | Validación de entradas | El sistema valida campos obligatorios, tipos, rangos, fechas, precios y cupos. | Alta | Las entradas inválidas generan errores controlados y no alteran los datos. |
| RNF-04 | Persistencia | La información se almacena en MySQL/MariaDB mediante `mysql.connector`. | Alta | Los datos permanecen disponibles después de cerrar y volver a ejecutar la aplicación. |
| RNF-05 | Integridad de datos | Las relaciones utilizan claves foráneas y restricciones; las reservas se procesan transaccionalmente. | Alta | No se confirman reservas parciales ni se descuentan cupos por encima de la disponibilidad. |
| RNF-06 | Mantenibilidad | El código se organiza en presentación, servicios, dominio y persistencia. | Media | Cada capa mantiene responsabilidades diferenciadas. |
| RNF-07 | Usabilidad | La interfaz de consola presenta opciones y mensajes en español. | Media | El usuario recibe mensajes comprensibles ante operaciones correctas o errores. |
| RNF-08 | Configuración segura | Las credenciales de base de datos y el token de inicialización se configuran mediante `.env`. | Alta | El archivo `.env` no se incluye en el repositorio ni se comparte. |

## 3. Alcance y decisiones de implementación

La implementación actual utiliza MySQL/MariaDB. No se declara compatibilidad con SQLite porque los DAO utilizan el conector oficial `mysql.connector`. La eliminación de destinos se implementa como retiro lógico para proteger la integridad referencial y conservar el historial.
