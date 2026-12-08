"""Solo administrador: cuentas (activar y asignar rol de usuario o cajero) y consulta de todas las ventas (RF-04, RF-13)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.extensions import db
from app.models import Usuario
from app.services import ValidacionError, auth_service, ventas_service
from app.utils.decorators import rol_requerido

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/cuentas")
@rol_requerido("administrador")
def cuentas():
    usuarios = (
        db.session.query(Usuario).filter(Usuario.rol != "administrador")
        .order_by(Usuario.rol, Usuario.nombre).all()
    )
    return render_template("admin/cuentas.html", usuarios=usuarios, seccion="cuentas")


@bp.route("/cuentas/<int:usuario_id>/activo/<int:valor>", methods=["POST"])
@rol_requerido("administrador")
def cuenta_activo(usuario_id, valor):
    try:
        usuario = auth_service.cambiar_activacion(usuario_id, bool(valor))
        flash(
            f"La cuenta de {usuario.nombre} fue {'activada' if usuario.activo else 'desactivada'}.", "exito"
        )
    except ValidacionError as error:
        flash(str(error), "error")
    return redirect(url_for("admin.cuentas"))


@bp.route("/cuentas/<int:usuario_id>/rol", methods=["POST"])
@rol_requerido("administrador")
def cuenta_rol(usuario_id):
    try:
        usuario = auth_service.cambiar_rol(usuario_id, request.form.get("rol", ""))
        flash(f"{usuario.nombre} ahora tiene el rol de {usuario.rol_etiqueta}.", "exito")
    except ValidacionError as error:
        flash(str(error), "error")
    return redirect(url_for("admin.cuentas"))


@bp.route("/ventas")
@rol_requerido("administrador")
def ventas():
    lista = ventas_service.listar_ventas()
    return render_template("admin/ventas.html", ventas=lista, seccion="ventas")
