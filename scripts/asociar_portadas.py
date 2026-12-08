"""Asocia las portadas de app/static/img/libros/ con los libros de la base por el nombre del archivo.

Por defecto es SOLO DE PRUEBA: muestra coincidencias, libros sin portada y archivos sin libro.
Con --aplicar guarda la ruta relativa (img/libros/nombre.ext) en libro.imagen.
No copia, mueve ni renombra imágenes.

Orden de emparejamiento: 1) nombre del archivo = título del libro (sin tildes, mayúsculas ni símbolos);
2) si no hay coincidencia exacta, por palabras: todas las palabras del nombre del archivo (por ejemplo
«algebra_sebastian_lazo.jpg») deben estar en el título + autor de UN solo libro. Los casos dudosos
(varios libros posibles) no se emparejan y quedan en el informe para asignarlos desde el sistema.

Uso:
    python scripts/asociar_portadas.py             # prueba
    python scripts/asociar_portadas.py --aplicar   # guarda en la base
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from app.utils.texto import normalizar  # noqa: E402

CARPETA_PORTADAS = RAIZ / "app" / "static" / "img" / "libros"
EXTENSIONES = {".png", ".jpg", ".jpeg", ".webp"}
PORTADA_DEFECTO = "portada_default.png"


def clave(texto: str) -> str:
    """Sin tildes ni mayúsculas; guiones, guiones bajos, puntos y símbolos pasan a espacios simples."""
    return re.sub(r"[\W_]+", " ", normalizar(unicodedata.normalize("NFKC", texto or ""))).strip()


def listar_archivos(carpeta: Path) -> list[str]:
    if not carpeta.is_dir():
        return []
    return sorted(
        f.name for f in carpeta.iterdir()
        if f.is_file() and f.suffix.lower() in EXTENSIONES and f.name != PORTADA_DEFECTO
    )


PALABRAS_VACIAS = {"de", "la", "el", "los", "las", "y", "en", "del", "para", "con", "un", "una", "al", "por", "o", "e", "a"}
_PAGINA = re.compile(r"^p\d{1,3}$")           # sufijos «_p23» de recortes de página
PUNTAJE_MINIMO = 0.3                          # palabras del archivo / palabras del libro (título + autor)
VENTAJA_MINIMA = 1.25                         # el mejor libro debe superar así al segundo


def _palabras(texto: str) -> set[str]:
    return {p for p in clave(texto).split() if p not in PALABRAS_VACIAS and not _PAGINA.match(p)}


def _tiene_sufijo_pagina(nombre: str) -> bool:
    return any(_PAGINA.match(p) for p in clave(Path(nombre).stem).split())


def _elegir_archivo(nombres):
    """Entre varios archivos del mismo libro prefiere el que no es recorte de página y, luego, el orden alfabético."""
    return sorted(nombres, key=lambda n: (_tiene_sufijo_pagina(n), n))[0]


def _emparejar_por_palabras(libros, archivos):
    """Segunda pasada: devuelve [(libro, archivo)] solo cuando el libro es el único candidato claro."""
    palabras_libro = {l.id: _palabras(l.titulo) | _palabras(getattr(l, "autor", None) or "") for l in libros}
    elegidos = {}
    for archivo in archivos:
        f = _palabras(Path(archivo).stem)
        if len(f) < 2:
            continue
        puntajes = sorted(
            ((len(f) / len(palabras_libro[l.id]), l) for l in libros if palabras_libro[l.id] and f <= palabras_libro[l.id]),
            key=lambda x: -x[0],
        )
        if not puntajes or puntajes[0][0] < PUNTAJE_MINIMO:
            continue
        if len(puntajes) > 1 and puntajes[0][0] < puntajes[1][0] * VENTAJA_MINIMA:
            continue                               # dos libros posibles: no se adivina
        elegidos.setdefault(puntajes[0][1].id, (puntajes[0][1], []))[1].append(archivo)
    return [(libro, _elegir_archivo(nombres)) for libro, nombres in elegidos.values()]


def emparejar(libros, archivos):
    """libros: iterable de objetos con .id y .titulo (y opcionalmente .autor). archivos: nombres de archivo.

    Devuelve (coincidencias, libros_sin_portada, archivos_sin_libro, ambiguos), donde coincidencias es
    una lista de (libro, archivo). Si varios libros comparten título, no se empareja nada para esa clave
    y se informa en «ambiguos». Si varios archivos son del mismo libro, se elige uno (ver _elegir_archivo).
    """
    libros = list(libros)
    por_titulo, por_archivo = {}, {}
    for libro in libros:
        por_titulo.setdefault(clave(libro.titulo), []).append(libro)
    for nombre in archivos:
        por_archivo.setdefault(clave(Path(nombre).stem), []).append(nombre)

    coincidencias, ambiguos = [], []
    for k, lista_archivos in por_archivo.items():
        lista_libros = por_titulo.get(k, [])
        if len(lista_libros) == 1:
            coincidencias.append((lista_libros[0], _elegir_archivo(lista_archivos)))
        elif lista_libros:
            ambiguos.append((k, [l.titulo for l in lista_libros], lista_archivos))

    ids_ambiguos = {l.id for k, _, _ in ambiguos for l in por_titulo[k]}
    nombres_ambiguos = {a for k, _, fa in ambiguos for a in fa}
    ocupados_libros = {l.id for l, _ in coincidencias} | ids_ambiguos
    ocupados_archivos = {a for k, fa in por_archivo.items() if len(por_titulo.get(k, [])) == 1 for a in fa} | nombres_ambiguos

    # Segunda pasada por palabras, solo con lo que sobró.
    restantes_libros = [l for l in libros if l.id not in ocupados_libros]
    restantes_archivos = [a for a in archivos if a not in ocupados_archivos]
    coincidencias += _emparejar_por_palabras(restantes_libros, restantes_archivos)

    emparejados_libros = {l.id for l, _ in coincidencias}
    usados_archivos = {a for _, a in coincidencias}
    sin_portada = [l for l in libros if l.id not in emparejados_libros and l.id not in ids_ambiguos]
    sin_libro = [a for a in archivos if a not in ocupados_archivos and a not in usados_archivos]
    return coincidencias, sin_portada, sin_libro, ambiguos


def ejecutar(aplicar: bool = False, carpeta: Path = CARPETA_PORTADAS, salida=print) -> dict:
    """Debe llamarse dentro de un contexto de aplicación Flask."""
    from app.extensions import db
    from app.models import Libro

    libros = db.session.query(Libro).order_by(Libro.titulo).all()
    archivos = listar_archivos(carpeta)
    coincidencias, sin_portada, sin_libro, ambiguos = emparejar(libros, archivos)

    salida(f"Modo: {'APLICAR' if aplicar else 'PRUEBA (no se guarda nada)'}")
    salida(f"Carpeta: {carpeta}  |  archivos de portada: {len(archivos)}  |  libros: {len(libros)}")
    salida(f"\nCoincidencias ({len(coincidencias)}):")
    for libro, archivo in coincidencias:
        salida(f"  [{libro.id}] {libro.titulo}  <-  {archivo}")
    salida(f"\nLibros sin portada ({len(sin_portada)}):")
    for libro in sin_portada:
        salida(f"  [{libro.id}] {libro.titulo}")
    salida(f"\nArchivos sin libro ({len(sin_libro)}):")
    for archivo in sin_libro:
        salida(f"  {archivo}")
    if ambiguos:
        salida(f"\nAmbiguos, no se emparejan ({len(ambiguos)}):")
        for k, titulos, nombres in ambiguos:
            salida(f"  «{k}»: libros={titulos} archivos={nombres}")

    if aplicar:
        for libro, archivo in coincidencias:
            libro.imagen = f"img/libros/{archivo}"
        db.session.commit()
        salida(f"\nGuardadas {len(coincidencias)} rutas en libro.imagen.")
    elif coincidencias:
        salida("\nPara guardar estas rutas ejecute de nuevo con --aplicar.")
    return {"coincidencias": len(coincidencias), "sin_portada": len(sin_portada),
            "sin_libro": len(sin_libro), "ambiguos": len(ambiguos)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--aplicar", action="store_true", help="guarda las rutas en libro.imagen (por defecto solo prueba)")
    parser.add_argument("--carpeta", type=Path, default=CARPETA_PORTADAS, help="carpeta de portadas (por defecto app/static/img/libros)")
    argumentos = parser.parse_args(argv)

    from app import create_app
    from config import Config

    ruta_db = Config.SQLALCHEMY_DATABASE_URI.removeprefix("sqlite:///")
    if Config.SQLALCHEMY_DATABASE_URI.startswith("sqlite:///") and not Path(ruta_db).exists():
        print(f"No existe la base de datos {ruta_db}. No se crea ninguna: nada que asociar.", file=sys.stderr)
        return 1
    with create_app().app_context():
        ejecutar(argumentos.aplicar, argumentos.carpeta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
