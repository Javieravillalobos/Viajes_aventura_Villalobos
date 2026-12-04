from dataclasses import dataclass
from typing import Optional

VALID_ROLES = ("client", "admin")
MAX_PASSWORD_HASH_LENGTH = 255


@dataclass
class User:
    email: str
    full_name: str
    password_hash: str
    role: str = "client"
    id: Optional[int] = None

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        clean_email = (self.email or "").strip().lower()
        if (
            not clean_email
            or "@" not in clean_email
            or "." not in clean_email.split("@")[-1]
        ):
            raise ValueError("El correo electrónico no es válido.")
        if len(clean_email) > 150:
            raise ValueError(
                "El correo electrónico no puede superar los 150 caracteres."
            )
        self.email = clean_email

        clean_name = (self.full_name or "").strip()
        if not clean_name:
            raise ValueError("El nombre completo es obligatorio.")
        if len(clean_name) > 150:
            raise ValueError(
                "El nombre completo no puede superar los 150 caracteres."
            )
        self.full_name = clean_name

        clean_role = (self.role or "").strip().lower()
        if clean_role not in VALID_ROLES:
            raise ValueError("El rol debe ser 'client' o 'admin'.")
        self.role = clean_role

        clean_hash = str(self.password_hash or "").strip()
        if not clean_hash:
            raise ValueError("El hash de contraseña es obligatorio.")
        if len(clean_hash) > MAX_PASSWORD_HASH_LENGTH:
            raise ValueError(
                f"El hash de contraseña no puede superar los {MAX_PASSWORD_HASH_LENGTH} caracteres."
            )
        self.password_hash = clean_hash

    def is_admin(self) -> bool:
        return self.role == "admin"

    def is_client(self) -> bool:
        return self.role == "client"