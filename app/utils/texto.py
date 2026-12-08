"""Normalización de texto para comparar sin distinguir tildes ni mayúsculas."""
import re
import unicodedata


def normalizar(texto: str | None) -> str:
    """'  Electrónica ' -> 'electronica' (sin tildes, en minúsculas, espacios colapsados)."""
    descompuesto = unicodedata.normalize("NFD", texto or "")
    sin_tildes = "".join(c for c in descompuesto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sin_tildes.casefold()).strip()
