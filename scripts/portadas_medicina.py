"""Enlaza las portadas de Medicina (archivos «tema_pNNN.jpg» de MEDICINA_portadas) con sus libros.

Los nombres de esos archivos son por tema y página, no por título, así que no los puede emparejar
asociar_portadas.py. Cada enlace de este script se revisó mirando la portada. Solo completa libros que
todavía no tienen portada; no pisa ninguna imagen ya asignada y no copia archivos (deben estar ya en
app/static/img/libros/).

Uso (desde la carpeta del proyecto, con el entorno virtual activado):
    python scripts/portadas_medicina.py             # solo muestra qué haría
    python scripts/portadas_medicina.py --aplicar   # guarda los enlaces en la base de datos
"""
import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

CARPETA = RAIZ / "app" / "static" / "img" / "libros"

# (título exacto del libro en la categoría Medicina) -> archivo de portada
PORTADAS = {
    "Química. Colección Medicina. Tomo II": "quimica_p004.jpg",
    "Matemática. Colección Medicina. Tomo II": "matematica_p005.jpg",
    "Diccionario médico ilustrado": "diccionario_p006.jpg",
    "Desarrollo humano": "desarrollo_p007.jpg",
    "Lenguaje. Prácticas y evaluaciones. Medicina (Primer Parcial)": "lenguaje_p008.jpg",
    "Oftalmología general": "oftalmologia_p009.jpg",
    "Clasificación de resultados de enfermería (NOC)": "clasificacion_resultados_p012.jpg",
    "Clasificación de intervenciones de enfermería (NIC)": "clasificacion_intervenciones_ieee_p014.jpg",
    "Manual de diagnóstico clínico y tratamiento": "diagnostico_p017.jpg",
    "Fisiología": "fisiologia_p018.jpg",
    "Bioquímica": "bioquimca_p019.jpg",
    "Parasitología médica": "parasitologia_taal_ste_p020.jpg",
    "Principios de bioquímica. Tomo 1": "bioquimica_p021.jpg",
    "Principios de bioquímica. Tomo 2": "bioquimica_p022.jpg",
    "Bioquímica ilustrada": "bioquimica_ot_p023.jpg",
    "Diagnóstico y tratamiento en pediatría": "diagnostico_p024.jpg",
    "Inmunología celular y molecular": "inmunologia_p025.jpg",
    "Biología esencial": "biologia_p026.jpg",
    "Histología": "histologia_p027.jpg",
    "Texto de histología. Atlas a color": "histologia_p028.jpg",
    "Fundamentos de biología": "biologia_p029.jpg",
    "Principios de anatomía y fisiología. Tomo I": "principios_anatomia_co_may_p031.jpg",
    "Principios de anatomía y fisiología. Tomo II": "principios_anatomia_co_may_p032.jpg",
    "Anatomía clínica": "anatomia_p033.jpg",
}


def ejecutar(aplicar=False, carpeta=CARPETA, salida=print):
    from app.extensions import db
    from app.models import Categoria, Libro

    categoria = db.session.query(Categoria).filter_by(nombre="Medicina").first()
    resumen = {"enlazados": 0, "con_portada": 0, "sin_archivo": 0, "sin_libro": 0}
    for titulo, archivo in PORTADAS.items():
        libros = []
        if categoria is not None:
            libros = db.session.query(Libro).filter_by(titulo=titulo, categoria_id=categoria.id).all()
        if len(libros) != 1:
            salida(f"  [no encontrado o repetido] {titulo}")
            resumen["sin_libro"] += 1
            continue
        libro = libros[0]
        if libro.imagen:
            resumen["con_portada"] += 1
            continue
        if not (Path(carpeta) / archivo).is_file():
            salida(f"  [falta el archivo {archivo}] {titulo}")
            resumen["sin_archivo"] += 1
            continue
        salida(f"  [{libro.id}] {titulo}  <-  {archivo}")
        if aplicar:
            libro.imagen = f"img/libros/{archivo}"
        resumen["enlazados"] += 1
    if aplicar:
        db.session.commit()
    salida(f"Enlazados: {resumen['enlazados']} | ya tenían portada: {resumen['con_portada']} | "
           f"sin archivo: {resumen['sin_archivo']} | sin libro: {resumen['sin_libro']}"
           + ("" if aplicar else "  (PRUEBA: no se guardó nada; use --aplicar)"))
    return resumen


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--aplicar", action="store_true", help="guardar los enlaces")
    args = parser.parse_args()
    from app import create_app

    with create_app().app_context():
        ejecutar(aplicar=args.aplicar)


if __name__ == "__main__":
    main()
