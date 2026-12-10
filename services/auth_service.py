
import hashlib
import hmac
import os
from typing import Optional

from domain.user import User
from persistence.user_dao import UserDAO
from persistence.database import load_env_file

VALID_ROLES = ("client", "admin")
MIN_PASSWORD_LENGTH = 8


class PermissionDeniedError(Exception):
    """Se lanza cuando no hay sesión activa o el rol no tiene permiso."""


class AuthService:
    """Gestiona autenticación de usuarios y control de acceso por rol."""

    def __init__(self, user_dao: Optional[UserDAO] = None) -> None:
        self.user_dao = user_dao or UserDAO()
        self.current_user: Optional[User] = None

    def _normalize_role(self, role: str) -> str:
        clean_role = (role or "").strip().lower()
        if clean_role not in VALID_ROLES:
            raise ValueError("El rol debe ser 'client' o 'admin'.")
        return clean_role

    def _hash_password(
        self, plain_password: str, salt_hex: Optional[str] = None
    ) -> str:
        if not plain_password or len(plain_password) < MIN_PASSWORD_LENGTH:
            raise ValueError(
                f"La contraseña debe tener al menos {MIN_PASSWORD_LENGTH} caracteres."
            )

        salt = bytes.fromhex(salt_hex) if salt_hex else os.urandom(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256", plain_password.encode("utf-8"), salt, 100_000
        )
        return f"{salt.hex()}${digest.hex()}"

    def _verify_password(self, plain_password: str, stored_hash: str) -> bool:
        if not plain_password or "$" not in stored_hash:
            return False

        parts = stored_hash.split("$", 1)
        if len(parts) != 2 or not parts[0] or not parts[1]:
            return False

        salt_hex, expected_hex = parts

        try:
            salt = bytes.fromhex(salt_hex)
            computed_digest = hashlib.pbkdf2_hmac(
                "sha256",
                plain_password.encode("utf-8"),
                salt,
                100_000,
            ).hex()
        except ValueError:
            return False

        return hmac.compare_digest(computed_digest, expected_hex)

    def register_client(
        self, email: str, full_name: str, password: str
    ) -> User:
        clean_email = (email or "").strip().lower()
        clean_name = (full_name or "").strip()
        password_hash = self._hash_password(password)

        new_user = User(
            email=clean_email,
            full_name=clean_name,
            role="client",
            password_hash=password_hash,
        )
        return self.user_dao.create(new_user)

    def create_user_with_role(
        self, email: str, full_name: str, password: str, role: str
    ) -> User:
        """Crea usuarios con rol explícito; solo un admin puede asignar roles."""
        self.require_admin()

        clean_email = (email or "").strip().lower()
        clean_name = (full_name or "").strip()
        clean_role = self._normalize_role(role)
        password_hash = self._hash_password(password)

        user = User(
            email=clean_email,
            full_name=clean_name,
            role=clean_role,
            password_hash=password_hash,
        )
        return self.user_dao.create(user)

    def bootstrap_first_admin(
        self,
        email: str,
        full_name: str,
        password: str,
        bootstrap_token: str,
    ) -> User:
        """Crea el primer administrador solo con token y si aún no existe uno."""

        # Carga las variables del archivo .env antes de validar el token.
        load_env_file()

        expected_token = os.getenv("ADMIN_BOOTSTRAP_TOKEN", "").strip()
        supplied_token = (bootstrap_token or "").strip()

        if not expected_token:
            raise ValueError(
                "Configura ADMIN_BOOTSTRAP_TOKEN en el archivo .env "
                "antes de crear el administrador inicial."
            )

        if not hmac.compare_digest(supplied_token, expected_token):
            raise PermissionDeniedError(
                "Token de configuración inicial incorrecto."
            )

        if self.user_dao.count_admins() > 0:
            raise PermissionDeniedError(
                "Ya existe un administrador. El alta inicial está deshabilitada."
            )

        clean_email = (email or "").strip().lower()
        clean_name = (full_name or "").strip()

        if not clean_email or "@" not in clean_email:
            raise ValueError("Ingresa un correo electrónico válido.")

        if not clean_name:
            raise ValueError("El nombre completo es obligatorio.")

        user = User(
            email=clean_email,
            full_name=clean_name,
            role="admin",
            password_hash=self._hash_password(password),
        )

        return self.user_dao.create(user)

    def login(self, email: str, password: str) -> User:
        clean_email = (email or "").strip().lower()
        user = self.user_dao.get_by_email(clean_email)

        if user is None or not self._verify_password(
            password, user.password_hash
        ):
            raise ValueError("Correo o contraseña incorrectos.")

        self.current_user = user
        return user

    def logout(self) -> None:
        self.current_user = None

    def require_authenticated(self) -> User:
        if self.current_user is None:
            raise PermissionDeniedError(
                "Debes iniciar sesión para realizar esta acción."
            )
        return self.current_user

    def require_role(self, *allowed_roles: str) -> User:
        user = self.require_authenticated()
        normalized = [r.strip().lower() for r in allowed_roles]

        if user.role not in normalized:
            roles_txt = " o ".join(normalized)
            raise PermissionDeniedError(
                f"Acceso denegado: esta acción requiere rol '{roles_txt}' "
                f"(rol actual: '{user.role}')."
            )

        return user

    def require_admin(self) -> User:
        return self.require_role("admin")

    def require_client(self) -> User:
        return self.require_role("client")
