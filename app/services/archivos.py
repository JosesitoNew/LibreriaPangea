"""Guarda imágenes subidas (portadas, categorías, banners) dentro de app/static/img."""
import os
import uuid

from flask import current_app
from werkzeug.utils import secure_filename

from app.services import ValidacionError

EXTENSIONES_PERMITIDAS = {"png", "jpg", "jpeg", "webp"}
CARPETAS_PERMITIDAS = {"libros", "categorias"}
MAX_BYTES = 2 * 1024 * 1024  # 2 MB


def guardar_imagen(archivo, carpeta: str):
    """Devuelve la ruta relativa dentro de static (p. ej. 'img/libros/x.png') o None si no se subió archivo."""
    if carpeta not in CARPETAS_PERMITIDAS:
        raise ValidacionError("Carpeta de imagen no permitida.")
    if archivo is None or not archivo.filename:
        return None
    nombre = secure_filename(archivo.filename)
    extension = nombre.rsplit(".", 1)[-1].lower() if "." in nombre else ""
    if extension not in EXTENSIONES_PERMITIDAS:
        raise ValidacionError("La imagen debe ser PNG, JPG o WEBP.")
    contenido = archivo.read(MAX_BYTES + 1)
    if len(contenido) > MAX_BYTES:
        raise ValidacionError("La imagen supera los 2 MB permitidos.")
    destino_dir = os.path.join(current_app.static_folder, "img", carpeta)
    os.makedirs(destino_dir, exist_ok=True)
    nuevo = f"{uuid.uuid4().hex[:10]}_{nombre}"
    with open(os.path.join(destino_dir, nuevo), "wb") as salida:
        salida.write(contenido)
    return f"img/{carpeta}/{nuevo}"
