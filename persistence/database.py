import os
from pathlib import Path
import mysql.connector
from mysql.connector import Error


def load_env_file() -> None:
    """Load key=value pairs from .env in project root if not already set."""
    dotenv_file = Path(__file__).resolve().parent.parent / ".env"
    if not dotenv_file.exists():
        return

    for line in dotenv_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _parse_port(raw_port: str) -> int:
    try:
        port = int(raw_port)
    except ValueError as exc:
        raise ValueError(f"Puerto de base de datos inválido: '{raw_port}'.") from exc
    if not (1 <= port <= 65535):
        raise ValueError(f"Puerto fuera de rango válido (1-65535): {port}.")
    return port


def get_db_config() -> dict:
    """Return MySQL/MariaDB connection configuration."""
    load_env_file()
    return {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "port": _parse_port(os.getenv("DB_PORT", "3309")),
        "database": os.getenv("DB_NAME", "viajes_aventura"),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
    }


def get_connection():
    """Create and return a MySQL/MariaDB connection."""
    config = get_db_config()
    return mysql.connector.connect(**config)


def test_connection() -> bool:
    """Run a repeatable connection check against MySQL/MariaDB."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT VERSION(), DATABASE();")
        version, db_name = cursor.fetchone()
        print(f"Conexión exitosa a {db_name} (versión servidor: {version}).")
        return True
    except Error as exc:
        print(f"Error al conectar con MySQL/MariaDB: {exc}")
        return False
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


if __name__ == "__main__":
    test_connection()