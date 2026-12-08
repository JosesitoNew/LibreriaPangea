"""Enlaza las portadas de Química (archivos del RAR INGENIERIA_QUIMICA) con los libros de la categoría Química.

Los nombres de esos archivos vienen corruptos (reconocimiento de texto) o son «Portada_pagina_NN» y «TERMODINAMICA»,
así que asociar_portadas.py solo los empareja automáticamente en 5 de 94. Cada enlace de la tabla PORTADAS se revisó
mirando la portada (título, autor y tomo). Como en portadas_medicina.py:
  - solo completa libros que todavía no tienen portada; no pisa ninguna imagen ya asignada;
  - no copia archivos: las imágenes deben estar ya en app/static/img/libros/;
  - sin --aplicar solo muestra qué haría.

Dos títulos repetidos con el mismo autor no se enlazan (no se sabría cuál es). Los libros de Química que siguen sin
portada tras esta tabla se listan al final; ver SIN_PORTADA_A_PROPOSITO para los casos dudosos.

Uso (desde la carpeta del proyecto, con el entorno virtual activado):
    python scripts/portadas_quimica.py             # solo muestra qué haría
    python scripts/portadas_quimica.py --aplicar   # guarda los enlaces en la base de datos
"""
import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

CARPETA = RAIZ / "app" / "static" / "img" / "libros"
CATEGORIA = "Química"

# (título exacto, autor exacto o None, archivo en app/static/img/libros/)
PORTADAS = [
    # Ya enlazados antes de esta tabla (se cuentan como «ya tenían portada»)
    ("Análisis químico cuantitativo", "Daniel C. Harris", "ANALISIS_QUIMICO.jpg"),
    ("Ingeniería de las reacciones químicas", "Octave Levenspiel", "INGENIERIA_DE_LAS_REACCIONES_QUIMICAS.jpg"),
    ("Problemas de fisicoquímica", "Ira N. Levine", "PROBLEMAS_DE_FISICOQUIMICA.jpg"),
    ("Química analítica cuantitativa. Volumen I", "Arthur I. Vogel", "QUIMICA_ANALITICA_CUANTITATIVA.jpg"),
    ("Química general moderna. Volumen I", "José A. Babor, José Ibarz Aznárez", "QUIMICA_GENERAL_MODERNA.jpg"),

    # Principios básicos y química general
    ("Principios básicos de la química I", "E. William Espinoza Alarcón", "PTI_BASICOS_DE_LA_QUIMICA.jpg"),
    ("Principios básicos de la química II y III", "E. William Espinoza Alarcón", "BRINGIEICS_BASICOS_DE_LA_QUIMICA_II_Y_Ill.jpg"),
    # Confianza media: la portada dice «Principios básicos de la química 2024» (firma Erlan William)
    ("Principios básicos de la química: Exámenes resueltos de gestiones 2010 - 2024. Tomo I", "Erlan William Espinoza Alarcón", "PRINCIPIOS_BASICOS_DELA_QUIMICA.jpg"),
    ("Química: Teoría y selección de problemas", "Rolando Polo Collantes", "COLECCION_PREUNIVERSITARIOS_Sfeor_a_Z_ZS_cheivibn_de_Problemas.jpg"),
    ("Química 2024: La enciclopedia", "Rubiños", "Pile_ENCICLOPEDIA_LA_QUIMICA_COMO_CIENCIA_NATURAL.jpg"),
    ("Química: Curso completo", "Yeremy Hugo Cáceres Laurencio", "Portada_pagina_81.jpg"),
    ("Química básica: 6700 problemas", "Rolando Álvarez", "Portada_pagina_93.jpg"),
    ("Química: Curso básico", "Elsa Franco de Molina, Lidia Verduguez Villarroel", "QUIMICA_7_C1_rico.jpg"),
    ("Química: Solucionario", "Raymond Chang", "QUIMICA_S_dlactonavie.jpg"),
    ("Química: Exploración íntima de la materia", "Félix Aucallanchi V.", "QUIMICA_AZ_plractsn_Cndoma_de_te_2.jpg"),
    ("Química: Teoría y práctica", "Walter Cartolín Rodríguez", "QUIMICA_Sear_yfrakca.jpg"),
    ("Química preuniversitaria: Fase 1", "Juan Carlos Paucara Guayta", "Portada_pagina_89.jpg"),
    ("Química elemental: Nomenclatura y formulación", "Iván Alexander Puña Coaquira", "QUIMICA_ELEMENTAL.jpg"),  # confianza media: solo el título
    ("Compendio de química", None, "QUIMICA_p31.jpg"),
    ("Química: Guía para la prueba de suficiencia académica", "E. William Espinoza Alarcón", "QUIMICA_p21.jpg"),
    ("Química superior: Exámenes de competencia", "E. William Espinoza Alarcón", "QUIMICA_SUPERIOR.jpg"),
    ("Química general", "Leonardo G. Coronel Rodríguez", "QUIMICA.jpg"),
    ("Química general", "Jerome L. Rosemberg, Lawrence M. Epstein", "QUIMICA_from.jpg"),
    ("Química general: Curso práctico de teoría y problemas", "Juan Goñi Galarza", "QUIMICA_GENERAL_p29.jpg"),
    ("Cómo resolver problemas en química general: Curso preuniversitario", "Leonardo G. Coronel Rodríguez", "QUIMICA_GENERAL_p27.jpg"),
    ("Teoría y problemas de química general. Tomo 4", "Ángel Delgadillo Camacho, Juan Carlos Delgadillo Camacho", "QUIMICA_GENERAL.jpg"),
    ("Teoría y problemas de química general. Tomo 5", "Ángel Delgadillo Camacho, Juan Carlos Delgadillo Camacho", "QUIMICA_GENERAL_p23.jpg"),
    ("Química: Fundamentos teóricos y aplicaciones. Tomo I", None, "QUIMICA_Sardamenb_ab_rices_y_aphoaciones.jpg"),
    ("Química: Análisis de principios y aplicaciones. Tomo II", None, "QUIMICA_ia_de_Principias_y_Apgar.jpg"),
    ("Química general: Exámenes primer parcial", "Joaquín Ronaldo Guaravia Ballón", "Portada_pagina_97.jpg"),
    ("Laboratorio de química analítica cualitativa", "Hilaire Huanca Santos A.", "Portada_pagina_96.jpg"),
    ("Guía de experiencias de laboratorio químico. Tercero de secundaria", "Juan Carlos Yugar Negrete", "LABORATORIO_QUIMICO.jpg"),
    ("Guía de experiencias de laboratorio químico. Tercer curso medio", "Juan Carlos Yugar Negrete", "LABORATORIO_QUIMICO_p73.jpg"),
    ("Guía de experiencias de laboratorio químico. Segundo curso medio", "Juan Carlos Yugar Negrete", "LABORATORIO_QUIMICO_p74.jpg"),

    # Química inorgánica y orgánica (nomenclatura, solucionarios y ejercicios)
    ("Química inorgánica: Nomenclatura y formulación", "Mariela Coyo Llanque", "QUIMICA_INORGANICA.jpg"),
    ("Teoría y ejercicios de nomenclatura química inorgánica", "Ángel Delgadillo Camacho, Juan Carlos Delgadillo Camacho", "QUIMICA_INORGANICA_p30.jpg"),
    ("Teoría y ejercicios de nomenclatura química orgánica", "Ángel Delgadillo Camacho, Juan Carlos Delgadillo Camacho", "QUIMICA_orcANica_Serre_y_irvwis_de_gee.jpg"),
    ("Química: Nomenclatura inorgánica. Tomo 2", "Héctor Chávez Ríos", "Portada_pagina_91.jpg"),
    ("Química orgánica: Nomenclatura y formulación", "Mariela Coyo Llanque", "QUIMICA_ORGANICA.jpg"),
    ("Química orgánica I: Solucionario laboratorio", "Joselin Callisaya Agramont, Yarmila Mariela Coyo", "QUIMICA_ORGANICA_SS_aluci_Onar_0_Laboratori.jpg"),
    ("Química orgánica I", "Susana Ríos R.", "QUIMICA_p8.jpg"),
    ("Química orgánica II", "Susana Ríos R.", "QUIMICA_p9.jpg"),
    ("Química orgánica. Volumen 1", "L. G. Wade", "QUIMICA_Srpanica.jpg"),
    ("Química orgánica. Volumen 2", "L. G. Wade", "QUIMICA_Yrs_HMiCG.jpg"),
    ("Química orgánica. Tomo I", "Morrison y Boyd", "QUIMICA_Gra_HMiCG.jpg"),
    ("Química orgánica. Tomo II", "Morrison y Boyd", "QUIMICA_Gra_HMiCG_p43.jpg"),
    ("Química orgánica. Tomo I", "John McMurry", "QUIMICA_Yrsanica.jpg"),
    ("Química orgánica. Tomo I", "Paula Yurkanis Bruice", "QUIMICA_p46.jpg"),
    ("Química orgánica. Tomo II", "Paula Yurkanis Bruice", "QUIMICA_p47.jpg"),
    ("Química orgánica I. Tomo I", "Mariela Coyo", "QUIMICA_Srph_nica.jpg"),           # 3 portadas idénticas: se asignan por nombre de archivo
    ("Química orgánica I. Tomo II", "Mariela Coyo", "QUIMICA_Srph_nica_p17.jpg"),
    ("Química orgánica I. Tomo III", "Mariela Coyo", "QUIMICA_Srph_nica_p18.jpg"),
    ("Ejercicios Química orgánica I. Tomo 1", "Hortencia Flores Mamani, Marcos Adolfo Paco Churata", "QUIMICA_YrpanccaT.jpg"),
    ("Ejercicios Química orgánica I. Tomo 2", "Hortencia Flores Mamani, Marcos Adolfo Paco Churata", "QUIMICA_YrpanccaT_p11.jpg"),
    ("Ejercicios Química orgánica II. Tomo 1", "Hortencia Flores Mamani, Marcos Adolfo Paco Churata", "QUIMICA_Srph_nica_LL.jpg"),
    ("Ejercicios Química orgánica II. Tomo 2", "Hortencia Flores Mamani, Marcos Adolfo Paco Churata", "QUIMICA_Srph_nica_LL_p13.jpg"),

    # Química analítica
    ("Química analítica cualitativa", "Arthur I. Vogel", "QUIMICA_ANALITICA_CUALITATIVA.jpg"),
    ("Química analítica cualitativa", "Guimer Maydana Mendoza", "QUIMICA_ANALITICA.jpg"),
    ("Fundamentos de química analítica", "Skoog, West, Holler, Crouch", "FUNDAMENTOS_QUIMICA.jpg"),

    # Fisicoquímica y termodinámica
    ("Fisicoquímica. Tomo I", "E. William Espinoza Alarcón", "FISICOQUIMICA.jpg"),
    ("Fisicoquímica. Volumen 1", "Ira N. Levine", "FISICOQUIMICA_Chanda_AGocibn.jpg"),
    ("Fisicoquímica. Volumen 2", "Ira N. Levine", "FISICOQUIMICA_Chanda_AGocibn_p39.jpg"),
    ("Fisicoquímica", "Raymond Chang", "FISICOQUIMICA_Para_ClENCAS_gui_micas_x_bidle_cas.jpg"),
    ("Fisicoquímica", "Gilbert W. Castellan", "FISICOQUIMICA_S_epunda_Zbebn.jpg"),
    ("Fisicoquímica: Problemas resueltos", "Garritz, Costas, Gázquez", "FISICOQUIMICA_SS_Wactorgeto.jpg"),
    # Cinco tomos con la misma portada (Pangea 2023): se asigna la misma imagen a cada tomo
    ("Teoría y problemas resueltos de fisicoquímica para ingeniería. Tomo I", "Pablo Velásquez Rocha", "FISICOQUIMICA_Para_Lggerieri_a.jpg"),
    ("Teoría y problemas resueltos de fisicoquímica para ingeniería. Tomo II", "Pablo Velásquez Rocha", "FISICOQUIMICA_Para_Lggerieri_a_p52.jpg"),
    ("Teoría y problemas resueltos de fisicoquímica para ingeniería. Tomo III", "Pablo Velásquez Rocha", "FISICOQUIMICA_Para_Lggerieri_a_p53.jpg"),
    ("Teoría y problemas resueltos de fisicoquímica para ingeniería. Tomo IV", "Pablo Velásquez Rocha", "FISICOQUIMICA_Para_Lggerieri_a_p54.jpg"),
    ("Teoría y problemas resueltos de fisicoquímica para ingeniería. Tomo V", "Pablo Velásquez Rocha", "FISICOQUIMICA_Para_Lggerieri_a_p55.jpg"),
    ("Termodinámica", "Iván Alexander Puña Coaquira", "Portada_pagina_78.jpg"),
    ("Problemas resueltos de termodinámica", "Van Wylen", "Portada_pagina_79.jpg"),
    ("Termodinámica para ingenieros", "Merle C. Potter, Craig W. Somerton", "Portada_pagina_94.jpg"),
    ("Transferencia de calor y masa: Fundamentos y aplicaciones", "Yunus A. Çengel, Afshin J. Ghajar", "Portada_pagina_80.jpg"),

    # Ingeniería química
    ("Operaciones unitarias en ingeniería química", "Warren L. McCabe, Julian C. Smith, Peter Harriott", "OPERACIONES_UNITARIAS_EN.jpg"),
    ("Manual del ingeniero químico. Volumen I", "Robert H. Perry, Don W. Green", "Portada_pagina_83.jpg"),
    ("Manual del ingeniero químico. Volumen II", "Robert H. Perry, Don W. Green", "Portada_pagina_84.jpg"),
    ("Manual del ingeniero químico. Volumen III", "Robert H. Perry, Don W. Green", "Portada_pagina_85.jpg"),
    ("Manual del ingeniero químico. Volumen IV", "Robert H. Perry, Don W. Green", "Portada_pagina_86.jpg"),
    ("Problemas de ingeniería química: Operaciones básicas. Volumen I", "Joaquín Ocón García, Gabriel Tojo Barreiro", "Portada_pagina_87.jpg"),
    ("Problemas de ingeniería química. Volumen II", "Joaquín Ocón García, Gabriel Tojo Barreiro", "Portada_pagina_88.jpg"),

    # Química 13.ª edición (Chang y Overby): tres portadas idénticas, asignadas por nombre de archivo
    ("Química 13ª edición", "Raymond Chang, Jason Overby", "QUIMICA_73a_Zifebn_TOMO_TOMOII.jpg"),
    ("Química 13ª edición. Tomo I", "Raymond Chang, Jason Overby", "QUIMICA_73_EBecibn_TOMO.jpg"),
    ("Química 13ª edición. Tomo II", "Raymond Chang, Jason Overby", "QUIMICA_73_dein_TOMO_Il.jpg"),
]

# Libros de Química que se dejan sin portada a propósito: la imagen disponible no corresponde al libro del catálogo.
SIN_PORTADA_A_PROPOSITO = {
    ("Química básica: Teoría y problemas resueltos", "Héctor Chávez Ríos"):
        "RAR: «Teoría y problemas resueltos de QUÍMICA BÁSICA para Ingeniería», autor Pablo Velásquez Rocha (no coincide el autor)",
    ("Química general", "E. William Espinoza Alarcón"): "no hay portada en el RAR",
    ("Química orgánica. Tomo II", "John McMurry"): "no hay portada en el RAR",
}


def ejecutar(aplicar=False, carpeta=CARPETA, salida=print):
    """Debe llamarse dentro de un contexto de aplicación Flask."""
    from app.extensions import db
    from app.models import Categoria, Libro

    categoria = db.session.query(Categoria).filter_by(nombre=CATEGORIA).first()
    resumen = {"enlazados": 0, "con_portada": 0, "sin_archivo": 0, "sin_libro": 0}
    ids_enlazados = set()
    for titulo, autor, archivo in PORTADAS:
        libros = []
        if categoria is not None:
            consulta = db.session.query(Libro).filter_by(titulo=titulo, categoria_id=categoria.id)
            consulta = consulta.filter(Libro.autor.is_(None) if autor is None else Libro.autor == autor)
            libros = consulta.all()
        if len(libros) != 1:
            salida(f"  [no encontrado o repetido] {titulo} / {autor or 'sin autor'}")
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
        ids_enlazados.add(libro.id)
        resumen["enlazados"] += 1
    if aplicar:
        db.session.commit()

    sin_portada = []
    if categoria is not None:
        sin_portada = [
            libro for libro in db.session.query(Libro)
            .filter(Libro.categoria_id == categoria.id, Libro.imagen.is_(None))
            .order_by(Libro.titulo).all()
            if libro.id not in ids_enlazados
        ]
    salida(f"\nLibros de {CATEGORIA} sin portada ({len(sin_portada)}):")
    for libro in sin_portada:
        motivo = SIN_PORTADA_A_PROPOSITO.get((libro.titulo, libro.autor))
        salida(f"  [{libro.id}] {libro.titulo} / {libro.autor or 'sin autor'}" + (f"  — {motivo}" if motivo else ""))
    salida(f"\nEnlazados: {resumen['enlazados']} | ya tenían portada: {resumen['con_portada']} | "
           f"sin archivo: {resumen['sin_archivo']} | no encontrados: {resumen['sin_libro']}"
           + ("" if aplicar else "  (PRUEBA: no se guardó nada; use --aplicar)"))
    if aplicar:
        salida(f"Guardadas {resumen['enlazados']} rutas en libro.imagen.")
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
