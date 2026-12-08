from decimal import Decimal
from typing import Optional

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class Libro(db.Model):
    __tablename__ = "libro"
    __table_args__ = (
        CheckConstraint("precio_venta > 0", name="ck_libro_precio"),
        CheckConstraint("stock >= 0", name="ck_libro_stock"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    autor: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    contenido: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    imagen: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    # NULL = precio no definido todavía (se muestra «Consultar precio»)
    precio_venta: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    stock: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    destacado: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categoria.id"), nullable=False)

    categoria: Mapped["Categoria"] = relationship(back_populates="libros")

    @property
    def disponible(self) -> bool:
        return bool(self.activo) and self.stock > 0

    @property
    def tiene_precio(self) -> bool:
        return self.precio_venta is not None

    @property
    def precio_texto(self) -> str:
        return f"{self.precio_venta:.2f} Bs." if self.tiene_precio else "Consultar precio"

    @property
    def estado(self) -> str:
        return "Disponible" if self.disponible else "No disponible"
