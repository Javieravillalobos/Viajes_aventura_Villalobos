from typing import List, Optional
from mysql.connector import Error
from domain.user import User
from persistence.database import get_connection


class UserDAO:
    """Acceso a datos para la tabla users en MySQL/MariaDB."""

    def _row_to_user(self, row: tuple) -> User:
        user_id, email, full_name, role, password_hash, _created_at = row
        return User(
            id=user_id,
            email=email,
            full_name=full_name,
            role=role,
            password_hash=password_hash,
        )

    def create(self, user: User) -> User:
        user.validate()
        sql = """
            INSERT INTO users (email, full_name, role, password_hash)
            VALUES (%s, %s, %s, %s)
        """
        params = (
            user.email.strip().lower(),
            user.full_name.strip(),
            user.role.strip().lower(),
            user.password_hash.strip(),
        )
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, params)
            conn.commit()
            user.id = cursor.lastrowid
            return user
        except Error as exc:
            if conn is not None:
                conn.rollback()
            if exc.errno == 1062:
                raise ValueError("Ya existe un usuario registrado con ese correo.") from exc
            raise RuntimeError(f"Error al crear usuario en BD: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def get_by_id(self, user_id: int) -> Optional[User]:
        sql = """
            SELECT id, email, full_name, role, password_hash, created_at
            FROM users
            WHERE id = %s
        """
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, (int(user_id),))
            row = cursor.fetchone()
            return self._row_to_user(row) if row else None
        except Error as exc:
            raise RuntimeError(f"Error al buscar usuario por ID: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def get_by_email(self, email: str) -> Optional[User]:
        clean_email = (email or "").strip().lower()
        sql = """
            SELECT id, email, full_name, role, password_hash, created_at
            FROM users
            WHERE email = %s
        """
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql, (clean_email,))
            row = cursor.fetchone()
            return self._row_to_user(row) if row else None
        except Error as exc:
            raise RuntimeError(f"Error al buscar usuario por correo: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def list_all(self) -> List[User]:
        sql = """
            SELECT id, email, full_name, role, password_hash, created_at
            FROM users
            ORDER BY id ASC
        """
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(sql)
            rows = cursor.fetchall()
            return [self._row_to_user(r) for r in rows]
        except Error as exc:
            raise RuntimeError(f"Error al listar usuarios: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()
    def count_admins(self) -> int:
        """Cuenta administradores existentes para proteger el alta inicial."""
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
            row = cursor.fetchone()
            return int(row[0]) if row else 0
        except Error as exc:
            raise RuntimeError(f"Error al verificar administradores: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()
