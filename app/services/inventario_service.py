"""Gestión de libros, categorías, destacados y movimientos de inventario (RF-05, RF-06, RF-11, RF-17)."""
from decimal import Decimal, InvalidOperation

from flask import current_app
from sqlalchemy import func, select

from app.extensions import db
from app.models import Categoria, Libro, MovimientoInventario
from app.services import ValidacionError

TIPOS_MOVIMIENTO = ("entrada", "salida", "ajuste")


def _texto(valor, maximo, nombre_campo, obligatorio=True):
    limpio = (valor or "").strip()
    if obligatorio and not limpio:
        raise ValidacionError(f"El campo {nombre_campo} es obligatorio.")
    if len(limpio) > maximo:
        raise ValidacionError(f"El campo {nombre_campo} supera los {maximo} caracteres.")
    return limpio or None


def validar_datos_libro(datos: dict) -> dict:
    """Valida los datos de un libro y devuelve un diccionario limpio. Lanza ValidacionError si algo falla."""
    texto_precio = str(datos.get("precio_venta") or "").strip().replace(",", ".")
    if texto_precio == "":
        raise ValidacionError("El precio es obligatorio.")
    try:
        precio = Decimal(texto_precio).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise ValidacionError("El precio debe ser un número válido.")
    if precio <= 0:
        raise ValidacionError("El precio debe ser mayor que cero.")
    try:
        stock = int(str(datos.get("stock", "0")).strip() or 0)
    except ValueError:
        raise ValidacionError("El stock debe ser un número entero.")
    if stock < 0:
        raise ValidacionError("El stock no puede ser negativo.")
    try:
        categoria_id = int(datos.get("categoria_id"))
    except (TypeError, ValueError):
        raise ValidacionError("Seleccione una categoría.")
    if db.session.get(Categoria, categoria_id) is None:
        raise ValidacionError("La categoría seleccionada no existe.")
    return {
        "titulo": _texto(datos.get("titulo"), 200, "título"),
        "autor": _texto(datos.get("autor"), 150, "autor", obligatorio=False),
        "contenido": _texto(datos.get("contenido"), 5000, "contenido", obligatorio=False),
        "precio_venta": precio,
        "stock": stock,
        "categoria_id": categoria_id,
    }


def crear_libro(datos: dict, imagen: str | None = None) -> Libro:
    limpio = validar_datos_libro(datos)
    libro = Libro(**limpio, imagen=imagen)
    db.session.add(libro)
    db.session.commit()
    return libro


def actualizar_libro(libro: Libro, datos: dict, imagen: str | None = None) -> Libro:
    """El stock no se edita aquí: solo cambia con movimientos de inventario."""
    limpio = validar_datos_libro({**datos, "stock": libro.stock})
    for campo, valor in limpio.items():
        setattr(libro, campo, valor)
    if imagen:
        libro.imagen = imagen
    db.session.commit()
    return libro


def cambiar_activo_libro(libro: Libro, activo: bool) -> Libro:
    libro.activo = bool(activo)
    if not activo:
        libro.destacado = False
    db.session.commit()
    return libro


def alternar_destacado_libro(libro: Libro) -> Libro:
    if not libro.destacado:
        total = db.session.scalar(select(func.count(Libro.id)).where(Libro.destacado.is_(True)))
        maximo = current_app.config["MAX_LIBROS_DESTACADOS"]
        if total >= maximo:
            raise ValidacionError(f"Ya hay {maximo} libros destacados. Quite uno antes de añadir otro.")
    libro.destacado = not libro.destacado
    db.session.commit()
    return libro


def crear_categoria(nombre: str, imagen: str | None = None) -> Categoria:
    limpio = _texto(nombre, 60, "nombre de la categoría")
    if db.session.query(Categoria).filter_by(nombre=limpio).first():
        raise ValidacionError("Ya existe una categoría con ese nombre.")
    categoria = Categoria(nombre=limpio, imagen=imagen)
    db.session.add(categoria)
    db.session.commit()
    return categoria


def actualizar_categoria(categoria: Categoria, nombre: str, imagen: str | None = None) -> Categoria:
    limpio = _texto(nombre, 60, "nombre de la categoría")
    otra = db.session.query(Categoria).filter(Categoria.nombre == limpio, Categoria.id != categoria.id).first()
    if otra:
        raise ValidacionError("Ya existe una categoría con ese nombre.")
    categoria.nombre = limpio
    if imagen:
        categoria.imagen = imagen
    db.session.commit()
    return categoria


def alternar_destacado_categoria(categoria: Categoria) -> Categoria:
    if not categoria.destacada:
        total = db.session.scalar(select(func.count(Categoria.id)).where(Categoria.destacada.is_(True)))
        maximo = current_app.config["MAX_CATEGORIAS_DESTACADAS"]
        if total >= maximo:
            raise ValidacionError(f"Ya hay {maximo} categorías destacadas. Quite una antes de añadir otra.")
    categoria.destacada = not categoria.destacada
    db.session.commit()
    return categoria


def registrar_movimiento(libro_id: int, usuario_id: int, tipo: str, cantidad: int) -> MovimientoInventario:
    """Entradas suman stock; ajustes suman o restan (nunca dejan stock negativo)."""
    from datetime import datetime

    if tipo not in TIPOS_MOVIMIENTO:
        raise ValidacionError("Tipo de movimiento no válido.")
    libro = db.session.get(Libro, libro_id)
    if libro is None:
        raise ValidacionError("El libro no existe.")
    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError):
        raise ValidacionError("La cantidad debe ser un número entero.")
    if tipo == "entrada":
        if cantidad <= 0:
            raise ValidacionError("La entrada debe ser una cantidad mayor que cero.")
        cambio = cantidad
    elif tipo == "ajuste":
        if cantidad == 0:
            raise ValidacionError("El ajuste no puede ser cero.")
        cambio = cantidad
    else:
        raise ValidacionError("Las salidas se registran solo con una venta.")
    if libro.stock + cambio < 0:
        raise ValidacionError("El ajuste dejaría el stock en negativo.")
    libro.stock += cambio
    movimiento = MovimientoInventario(
        libro_id=libro.id, usuario_id=usuario_id, tipo=tipo, cantidad=cantidad, fecha_hora=datetime.now()
    )
    db.session.add(movimiento)
    db.session.commit()
    return movimiento
