# Viajes Aventura

Sistema de gestión turística desarrollado en Python con programación orientada a objetos y arquitectura por capas. Integra la gestión de destinos, paquetes, salidas, reservas, pasajeros y seguimiento del viaje.

## Funcionalidades

- Registro de clientes e inicio/cierre de sesión.
- Gestión administrativa de destinos mediante CRUD y retiro lógico para conservar referencias históricas.
- Creación de paquetes con itinerario ordenado de **al menos dos destinos**.
- Programación de salidas con fechas, precio y cupos.
- Reservas para uno o más pasajeros, con validación de disponibilidad y precio unitario congelado.
- Consulta del historial propio; consulta general y seguimiento administrativo protegidos por rol.
- Registro y consulta de etapas de seguimiento del viaje.
- Contraseñas almacenadas con PBKDF2-HMAC-SHA256 y comparación de hashes en tiempo constante.

## Arquitectura y estructura

- `main.py`: interfaz de consola.
- `services/`: reglas de negocio, autenticación y autorización.
- `domain/`: entidades y validaciones del dominio.
- `persistence/`: acceso a datos mediante DAO.
- `sql/`: esquema de creación de la base de datos.
- `docs/`: requerimientos y documentación técnica.

## Requisitos

- Python 3.10 o superior.
- MySQL o MariaDB con InnoDB.
- Paquete `mysql-connector-python`.

Instalación del conector:

```bash
python -m pip install mysql-connector-python
```

## Configuración

1. Crea una base de datos ejecutando `sql/01_schema_viajes_aventura.sql` en MySQL/MariaDB. **Advertencia:** el script de esquema elimina y vuelve a crear las tablas existentes del proyecto; respalda cualquier información antes de ejecutarlo nuevamente.
2. Copia `.env.example` como `.env`.
3. Completa `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` y `DB_PASSWORD` según tu servidor.
4. Cambia `ADMIN_BOOTSTRAP_TOKEN` por una clave privada larga. No compartas ni publiques el archivo `.env`.
5. Ejecuta `python main.py`.

## Primer administrador y seguridad

En el primer inicio, utiliza la opción 3 para crear el administrador inicial. La operación exige el token configurado en `ADMIN_BOOTSTRAP_TOKEN` y solo se permite cuando la base de datos todavía no contiene administradores. Una vez creado, la opción deja de estar disponible funcionalmente. Los usuarios posteriores se registran como clientes; la asignación de roles requiere una sesión administrativa.

Las contraseñas se procesan con PBKDF2-HMAC-SHA256 y salt aleatorio. Las consultas SQL utilizan parámetros del conector. Las operaciones de reserva y pasajeros se ejecutan en una transacción, incluyendo el descuento de cupos.

## Ejecución y comprobación

```bash
python main.py
```

Desde el menú puedes registrar clientes, iniciar sesión, administrar destinos y paquetes, programar salidas, crear y consultar reservas y registrar seguimiento. La conexión requiere que el servidor MySQL/MariaDB esté activo y que el esquema haya sido creado previamente.

## Alcance de persistencia

La implementación entregada utiliza MySQL/MariaDB. No se declara soporte SQLite porque los DAO del proyecto están implementados con `mysql.connector`.

## Pruebas automatizadas disponibles

Ejecuta las pruebas unitarias de las reglas del dominio con:

```bash
python -m unittest discover -s tests -v
```

Estas pruebas verifican que un paquete requiera al menos dos destinos y que no permita repetir destinos. Las pruebas de integración con la base de datos requieren un servidor MySQL/MariaDB configurado y activo.
