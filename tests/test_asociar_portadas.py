"""Etapa 4: script scripts/asociar_portadas.py (prueba por defecto, --aplicar guarda rutas)."""
from app.extensions import db
from app.models import Libro
from scripts import asociar_portadas as ap


def _carpeta(tmp_path, *nombres):
    for n in nombres:
        (tmp_path / n).write_bytes(b"x")
    return tmp_path


def test_clave_ignora_tildes_mayusculas_espacios_y_guiones():
    assert ap.clave("Cálculo  de-una_variable") == ap.clave("calculo DE una variable") == "calculo de una variable"


def test_prueba_no_guarda_y_aplicar_guarda_ruta_relativa(app, datos, tmp_path):
    carpeta = _carpeta(tmp_path, "calculo-de-una-variable.JPG", "portada_default.png", "huerfano.png", "LEEME.txt")
    salida = []
    resumen = ap.ejecutar(aplicar=False, carpeta=carpeta, salida=salida.append)
    assert resumen == {"coincidencias": 1, "sin_portada": 1, "sin_libro": 1, "ambiguos": 0}
    assert db.session.get(Libro, datos["agotado"]).imagen is None
    texto = "\n".join(salida)
    assert "Libros sin portada (1)" in texto and "huerfano.png" in texto
    assert "portada_default.png" not in texto.split("Archivos sin libro")[1]
    ap.ejecutar(aplicar=True, carpeta=carpeta, salida=lambda *_: None)
    assert db.session.get(Libro, datos["agotado"]).imagen == "img/libros/calculo-de-una-variable.JPG"
    assert db.session.get(Libro, datos["libro"]).imagen is None
    assert sorted(p.name for p in carpeta.iterdir()) == sorted(["calculo-de-una-variable.JPG", "portada_default.png", "huerfano.png", "LEEME.txt"])


def test_varios_archivos_del_mismo_libro_se_elige_uno_sin_recorte_de_pagina(app, datos, tmp_path):
    carpeta = _carpeta(tmp_path, "Calculo de una variable_p12.png", "calculo_de_una_variable.jpg")
    resumen = ap.ejecutar(aplicar=True, carpeta=carpeta, salida=lambda *_: None)
    assert resumen["coincidencias"] == 1 and resumen["ambiguos"] == 0
    assert db.session.get(Libro, datos["agotado"]).imagen == "img/libros/calculo_de_una_variable.jpg"


def test_nombre_con_palabras_del_titulo_y_autor_se_empareja_por_palabras(app, datos, tmp_path):
    libro = db.session.get(Libro, datos["libro"])
    libro.titulo, libro.autor = "Álgebra lineal aplicada", "Sebastian Lazo"
    db.session.commit()
    carpeta = _carpeta(tmp_path, "algebra_lineal_sebastian_lazo.jpg", "quimica_general.jpg")
    ap.ejecutar(aplicar=True, carpeta=carpeta, salida=lambda *_: None)
    assert db.session.get(Libro, datos["libro"]).imagen == "img/libros/algebra_lineal_sebastian_lazo.jpg"


def test_cada_portada_del_proyecto_coincide_con_un_libro_unico_del_catalogo():
    """Las portadas con nombre-con-guiones de app/static/img/libros/ deben llamarse como el título de un único libro."""
    import importar_catalogo as imp
    libros, _ = imp.preparar(imp.leer_catalogo())
    por_clave = {}
    for libro in libros:
        por_clave.setdefault(ap.clave(libro["titulo"]), []).append(libro["titulo"])
    archivos = ap.listar_archivos(ap.CARPETA_PORTADAS)
    assert archivos, "no hay portadas en app/static/img/libros/"
    for archivo in (a for a in archivos if "-" in a):   # portadas del proyecto (nombre-con-guiones); las del catálogo propio pueden variar
        titulos = por_clave.get(ap.clave(archivo.rsplit(".", 1)[0]), [])
        assert len(titulos) == 1, f"{archivo}: coincide con {len(titulos)} libros"
