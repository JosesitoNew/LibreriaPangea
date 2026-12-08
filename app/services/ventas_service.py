"""Registro de ventas: valida stock y descuenta existencias dentro de UNA transacción (RF-09, RF-10)."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import DetalleVenta, Libro, MovimientoInventario, Venta
from app.services import ValidacionError


class VentaError(ValidacionError):
    """La venta no se registró; no se modificó ningún stock."""


def registrar_venta(usuario_id: int, items: list[dict]) -> Venta:
    """items: lista de {'libro_id': int, 'cantidad': int}. Todo o nada."""
    if not items:
        raise VentaError("La venta no tiene libros. Agregue al menos uno.")

    lineas: dict[int, int] = {}
    for item in items:
        try:
            libro_id = int(item["libro_id"])
            cantidad = int(item["cantidad"])
        except (KeyError, TypeError, ValueError):
            raise VentaError("Cada línea debe tener un libro y una cantidad válida.")
        if cantidad <= 0:
            raise VentaError("La cantidad debe ser mayor que cero.")
        lineas[libro_id] = lineas.get(libro_id, 0) + cantidad

    try:
        ahora = datetime.now()
        venta = Venta(usuario_id=usuario_id, fecha_hora=ahora, total=Decimal("0.00"))
        db.session.add(venta)
        db.session.flush()

        total = Decimal("0.00")
        movimientos = []
        for libro_id, cantidad in lineas.items():
            libro = db.session.execute(select(Libro).where(Libro.id == libro_id)).scalar_one_or_none()
            if libro is None or not libro.activo:
                raise VentaError("Uno de los libros ya no está disponible para la venta.")
            if libro.precio_venta is None:
                raise VentaError(f"«{libro.titulo}» todavía no tiene precio. Asígnelo antes de venderlo.")
            if libro.stock < cantidad:
                raise VentaError(
                    f"No hay suficientes ejemplares de «{libro.titulo}». Disponibles: {libro.stock}."
                )
            libro.stock -= cantidad
            subtotal = libro.precio_venta * cantidad
            total += subtotal
            venta.detalles.append(
                DetalleVenta(
                    libro_id=libro.id,
                    cantidad=cantidad,
                    precio_unitario=libro.precio_venta,
                    subtotal=subtotal,
                )
            )
            movimientos.append(
                MovimientoInventario(
                    libro_id=libro.id, usuario_id=usuario_id, tipo="salida",
                    cantidad=cantidad, venta_id=venta.id, fecha_hora=ahora,
                )
            )
        venta.total = total
        db.session.add_all(movimientos)
        db.session.commit()
        return venta
    except VentaError:
        db.session.rollback()
        raise
    except SQLAlchemyError:
        db.session.rollback()
        raise VentaError("No se pudo registrar la venta. Intente de nuevo.")


def listar_ventas(limite: int = 200):
    return db.session.scalars(select(Venta).order_by(Venta.fecha_hora.desc()).limit(limite)).all()
