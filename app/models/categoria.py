from typing import Optional

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class Categoria(db.Model):
    __tablename__ = "categoria"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    imagen: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    destacada: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    libros: Mapped[list["Libro"]] = relationship(back_populates="categoria")
