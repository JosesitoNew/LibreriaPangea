"""Libros y categorías: alta, edición, destacados, activación y movimientos. Los gestionan el administrador y el cajero (RF-05, RF-06, RF-11, RF-17)."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.extensions import db
from app.models import Categoria, Libro
from app.services import ValidacionError, archivos, inventario_service
from app.utils.decorators import rol_requerido
from app.utils.texto import normalizar

bp = Blueprint("inventario", __name__, url_prefix="/admin")

# Quienes pueden añadir y editar libros y categorías (el rol «usuario» solo visualiza).
GESTORES = ("administrador", "vendedor")


def _libro_o_404(libro_id):
    libro = db.session.get(Libro, libro_id)
    if libro is None:
        abort(404)
    return libro


def _categorias():
    return db.session.query(Categoria).order_by(Categoria.nombre).all()


@bp.route("/libros")
@rol_requerido(*GESTORES)
def libros():
    todos = db.session.query(Libro).order_by(Libro.titulo).all()
    texto = request.args.get("q", "").strip()[:100]
    lista = todos
    if texto:
        buscado = normalizar(texto)
        lista = [l for l in todos if buscado in normalizar(f"{l.titulo} {l.autor or ''} {l.categoria.nombre}")]
    return render_template("admin/libros.html", libros=lista, todos=todos, texto=texto,
                           categorias=_categorias(), seccion="libros")


@bp.route("/libros/nuevo", methods=["GET", "POST"])
@rol_requerido(*GESTORES)
def libro_nuevo():
    if request.method == "POST":
        try:
            imagen = archivos.guardar_imagen(request.files.get("imagen"), "libros")
            inventario_service.crear_libro(request.form, imagen=imagen)
        except ValidacionError as error:
            flash(str(error), "error")
        else:
            flash("Libro registrado correctamente.", "exito")
            return redirect(url_for("inventario.libros"))
    return render_template("admin/libro_form.html", libro=None, categorias=_categorias(), seccion="libros")


@bp.route("/libros/<int:libro_id>/editar", methods=["GET", "POST"])
@rol_requerido(*GESTORES)
def libro_editar(libro_id):
    libro = _libro_o_404(libro_id)
    if request.method == "POST":
        try:
            imagen = archivos.guardar_imagen(request.files.get("imagen"), "libros")
            inventario_service.actualizar_libro(libro, request.form, imagen=imagen)
        except ValidacionError as error:
            flash(str(error), "error")
        else:
            flash("Libro actualizado.", "exito")
            return redirect(url_for("inventario.libros"))
    return render_template("admin/libro_form.html", libro=libro, categorias=_categorias(), seccion="libros")


@bp.route("/libros/<int:libro_id>/destacar", methods=["POST"])
@rol_requerido(*GESTORES)
def libro_destacar(libro_id):
    libro = _libro_o_404(libro_id)
    try:
        inventario_service.alternar_destacado_libro(libro)
        flash("Destacado actualizado.", "exito")
    except ValidacionError as error:
        flash(str(error), "error")
    return redirect(url_for("inventario.libros"))


@bp.route("/libros/<int:libro_id>/activo", methods=["POST"])
@rol_requerido(*GESTORES)
def libro_activo(libro_id):
    libro = _libro_o_404(libro_id)
    inventario_service.cambiar_activo_libro(libro, request.form.get("activo") == "1")
    flash("Estado del libro actualizado.", "exito")
    return redirect(url_for("inventario.libros"))


@bp.route("/libros/movimiento", methods=["POST"])
@rol_requerido(*GESTORES)
def libro_movimiento():
    try:
        from flask_login import current_user
        inventario_service.registrar_movimiento(
            int(request.form.get("libro_id", 0)),
            current_user.id,
            request.form.get("tipo", ""),
            request.form.get("cantidad", 0),
        )
        flash("Movimiento de inventario registrado.", "exito")
    except (ValidacionError, ValueError) as error:
        flash(str(error), "error")
    return redirect(url_for("inventario.libros"))


@bp.route("/categorias")
@rol_requerido(*GESTORES)
def categorias():
    return render_template("admin/categorias.html", categorias=_categorias(), seccion="categorias")


@bp.route("/categorias/nueva", methods=["POST"])
@rol_requerido(*GESTORES)
def categoria_nueva():
    try:
        imagen = archivos.guardar_imagen(request.files.get("imagen"), "categorias")
        inventario_service.crear_categoria(request.form.get("nombre", ""), imagen=imagen)
        flash("Categoría creada.", "exito")
    except ValidacionError as error:
        flash(str(error), "error")
    return redirect(url_for("inventario.categorias"))


@bp.route("/categorias/<int:categoria_id>/destacar", methods=["POST"])
@rol_requerido(*GESTORES)
def categoria_destacar(categoria_id):
    categoria = db.session.get(Categoria, categoria_id)
    if categoria is None:
        abort(404)
    try:
        inventario_service.alternar_destacado_categoria(categoria)
        flash("Categoría destacada actualizada.", "exito")
    except ValidacionError as error:
        flash(str(error), "error")
    return redirect(url_for("inventario.categorias"))


@bp.route("/categorias/<int:categoria_id>/editar", methods=["GET", "POST"])
@rol_requerido(*GESTORES)
def categoria_editar(categoria_id):
    categoria = db.session.get(Categoria, categoria_id)
    if categoria is None:
        abort(404)
    if request.method == "POST":
        try:
            imagen = archivos.guardar_imagen(request.files.get("imagen"), "categorias")
            inventario_service.actualizar_categoria(categoria, request.form.get("nombre", ""), imagen=imagen)
        except ValidacionError as error:
            flash(str(error), "error")
        else:
            flash("Categoría actualizada.", "exito")
            return redirect(url_for("inventario.categorias"))
    return render_template("admin/categoria_form.html", categoria=categoria, seccion="categorias")
