from datetime import datetime

from flask_login import UserMixin
from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db

# «vendedor» es el rol del cajero (se conserva el valor interno; en pantalla se muestra «Cajero»).
ROLES = ("usuario", "vendedor", "administrador")
ROLES_ETIQUETA = {"usuario": "Usuario", "vendedor": "Cajero", "administrador": "Administrador"}


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuario"
    __table_args__ = (CheckConstraint("rol IN ('usuario', 'vendedor', 'administrador')", name="ck_usuario_rol"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    correo: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    contrasena_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    rol: Mapped[str] = mapped_column(String(20), nullable=False, default="usuario")
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    intentos_fallidos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bloqueado_hasta: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    def set_password(self, password: str) -> None:
        self.contrasena_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.contrasena_hash, password)

    @property
    def is_active(self) -> bool:
        """Flask-Login solo permite iniciar sesión a cuentas activas."""
        return bool(self.activo)

    @property
    def es_administrador(self) -> bool:
        return self.rol == "administrador"

    @property
    def puede_gestionar_catalogo(self) -> bool:
        """Administrador y cajero añaden y editan libros y categorías; el usuario solo visualiza."""
        return self.rol in ("administrador", "vendedor")

    @property
    def rol_etiqueta(self) -> str:
        return ROLES_ETIQUETA.get(self.rol, self.rol)
