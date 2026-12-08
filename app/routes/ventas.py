"""Panel del cajero: buscador de libros con stock y registro de ventas (RF-09, RF-10)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.services import ValidacionError, ventas_service
from app.utils.decorators import rol_requerido

bp = Blueprint("ventas", __name__, url_prefix="/panel")


@bp.route("/vendedor")
@rol_requerido("vendedor")
def panel():
    from app.models import Libro
    from app.extensions import db
    from sqlalchemy import select
    activos = db.session.scalars(select(Libro).where(Libro.activo.is_(True)).order_by(Libro.titulo)).all()
    libros_venta = [
        {"id": l.id, "titulo": l.titulo, "autor": l.autor or "",
         "precio": float(l.precio_venta) if l.precio_venta is not None else None, "stock": l.stock}
        for l in activos
    ]
    return render_template("ventas/panel.html", libros_venta=libros_venta)


@bp.route("/vendedor/venta", methods=["POST"])
@rol_requerido("vendedor")
def registrar_venta():
    items = []
    for libro_id, cantidad in zip(request.form.getlist("libro_id"), request.form.getlist("cantidad")):
        if libro_id:
            items.append({"libro_id": libro_id, "cantidad": cantidad or 0})
    try:
        venta = ventas_service.registrar_venta(current_user.id, items)
    except ValidacionError as error:
        flash(str(error), "error")
    else:
        flash(
            f"Venta registrada correctamente por {venta.total:.2f} Bs. El stock de los libros se actualizó.",
            "exito",
        )
    return redirect(url_for("ventas.panel"))
