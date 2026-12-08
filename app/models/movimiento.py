from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class MovimientoInventario(db.Model):
    __tablename__ = "movimiento_inventario"
    __table_args__ = (
        CheckConstraint("tipo IN ('entrada', 'salida', 'ajuste')", name="ck_movimiento_tipo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    libro_id: Mapped[int] = mapped_column(ForeignKey("libro.id"), nullable=False)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"), nullable=False)
    tipo: Mapped[str] = mapped_column(String(10), nullable=False)
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    venta_id: Mapped[Optional[int]] = mapped_column(ForeignKey("venta.id"), nullable=True)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    libro: Mapped["Libro"] = relationship()
    usuario: Mapped["Usuario"] = relationship()
