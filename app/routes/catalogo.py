"""Catálogo público: sin cuenta, solo lectura (RF-07, RF-08, RF-14 a RF-16, RF-18, RF-19)."""
from flask import Blueprint, abort, render_template, request

from app.extensions import db
from app.models import Categoria, Libro
from app.services import catalogo_service

bp = Blueprint("catalogo", __name__)

DOCUMENTOS_LEGALES = {
    "terminos": "Términos de uso",
    "privacidad": "Política de privacidad",
}


@bp.route("/")
def inicio():
    return render_template(
        "catalogo/inicio.html",
        categorias_destacadas=catalogo_service.categorias_destacadas(),
        libros_destacados=catalogo_service.libros_destacados(),
        menu=catalogo_service.menu_categorias(),
    )


@bp.route("/buscar")
def buscar():
    texto = request.args.get("q", "").strip()
    libros = []
    aviso = None
    if texto and len(texto) < 2:
        aviso = "Escriba al menos 2 caracteres para buscar."
    elif texto:
        libros = catalogo_service.buscar(texto)
        if not libros:
            aviso = "No encontramos libros con ese texto. Intente con otro título o autor."
    return render_template(
        "catalogo/buscar.html",
        texto=texto, libros=libros, aviso=aviso, categoria=None,
        menu=catalogo_service.menu_categorias(),
    )


@bp.route("/categoria/<int:categoria_id>")
def categoria(categoria_id):
    cat = db.session.get(Categoria, categoria_id)
    if cat is None:
        abort(404)
    libros = catalogo_service.buscar(categoria_id=categoria_id)
    return render_template(
        "catalogo/buscar.html",
        texto="", libros=libros, categoria=cat,
        aviso=None if libros else "Esta categoría aún no tiene libros disponibles.",
        menu=catalogo_service.menu_categorias(),
    )


@bp.route("/libro/<int:libro_id>")
def libro(libro_id):
    item = db.session.get(Libro, libro_id)
    if item is None or not item.activo:
        abort(404)
    return render_template("catalogo/libro.html", libro=item, menu=catalogo_service.menu_categorias())


@bp.route("/tiendas")
def tiendas():
    return render_template("catalogo/tiendas.html", menu=catalogo_service.menu_categorias())


@bp.route("/legal/<documento>")
def legal(documento):
    if documento not in DOCUMENTOS_LEGALES:
        abort(404)
    return render_template(
        "catalogo/legal.html",
        titulo=DOCUMENTOS_LEGALES[documento],
        menu=catalogo_service.menu_categorias(),
    )
