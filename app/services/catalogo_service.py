"""Consultas del catálogo público: destacados, categorías, búsqueda y enlaces de WhatsApp (RF-07, RF-08, RF-14 a RF-16)."""
from urllib.parse import quote

from flask import current_app
from sqlalchemy import func, select

from app.extensions import db
from app.models import Categoria, Libro
from app.utils.texto import normalizar
from config import TIENDA


def categorias_destacadas():
    limite = current_app.config["MAX_CATEGORIAS_DESTACADAS"]
    return db.session.scalars(
        select(Categoria).where(Categoria.destacada.is_(True)).order_by(Categoria.nombre).limit(limite)
    ).all()


def libros_destacados():
    limite = current_app.config["MAX_LIBROS_DESTACADOS"]
    return db.session.scalars(
        select(Libro).where(Libro.destacado.is_(True), Libro.activo.is_(True))
        .order_by(Libro.titulo).limit(limite)
    ).all()


def menu_categorias():
    """Categorías con el número de libros activos de cada una (menú lateral)."""
    filas = db.session.execute(
        select(Categoria, func.count(Libro.id))
        .outerjoin(Libro, (Libro.categoria_id == Categoria.id) & (Libro.activo.is_(True)))
        .group_by(Categoria.id)
        .order_by(Categoria.nombre)
    ).all()
    return [{"categoria": categoria, "total": total} for categoria, total in filas]


def buscar(texto: str = "", categoria_id: int | None = None):
    """Libros activos cuyo título, autor o categoría contienen el texto, ignorando tildes y mayúsculas.

    Se filtra en Python sobre los libros activos (catálogo pequeño): evita registrar funciones en cada
    conexión SQLite y funciona igual con cualquier base de datos.
    """
    consulta = select(Libro).join(Categoria).where(Libro.activo.is_(True))
    if categoria_id:
        consulta = consulta.where(Libro.categoria_id == categoria_id)
    libros = db.session.scalars(consulta.order_by(Libro.titulo)).all()
    buscado = normalizar((texto or "")[:100])
    if not buscado:
        return libros
    return [
        libro for libro in libros
        if buscado in normalizar(f"{libro.titulo} {libro.autor or ''} {libro.categoria.nombre}")
    ]


def whatsapp_url(libro: Libro) -> str:
    """Enlace wa.me con un mensaje inicial que identifica el libro consultado."""
    if libro.disponible:
        mensaje = f"Hola, quisiera consultar por el libro: {libro.titulo}"
    else:
        mensaje = f"Hola, el libro «{libro.titulo}» figura como no disponible. ¿Volverá a estar en stock?"
    return f"https://wa.me/{TIENDA['whatsapp_principal']}?text={quote(mensaje)}"
