"""Pruebas de la importación del catálogo real (importar_catalogo.py) y de los libros sin precio."""
from decimal import Decimal

import pytest

import importar_catalogo as imp
from app.extensions import db
from app.models import Categoria, Libro
from app.services import ValidacionError, inventario_service, ventas_service

TXT = """catalogo MATEMATICAS:

TITULO: Álgebra lineal
AUTOR: Ana Autora
CATEGORIA: INGE MATEMATICA.pdf
PRECIO: 55
STOCK: 3
CONTENIDO:
- Matrices
- Determinantes
---
TITULO: Cálculo II
AUTOR:
CATEGORIA: INGE MATEMATICA.pdf
PRECIO: 5
STOCK: 1
CONTENIDO:
- Límites
---
TITULO: Cálculo II
AUTOR:
CATEGORIA: INGE MATEMATICA.pdf
PRECIO: 5
STOCK: 1
CONTENIDO:
- Límites
---

CATALOGO EDUCACION INFANTIL:

TITULO: Fábulas de Esopo AUTOR: Everardo Zapata CATEGORIA:
EDUCACION INFANTIL PRECIO: 12 STOCK: 2 CONTENIDO: - Cuento para
niños - Moraleja —

INGENIERIA ESPECIALIZADAS:

TITULO: Solucionario Mecánica de fluidos
AUTOR: Alguien
CATEGORIA: INGENIERIA_ESPECIALIDADES.pdf
PRECIO: AGOTADO
STOCK: 0
CONTENIDO:
- Fluidos
---

CATALOGO INGENIERIA CIVIL :

CATEGORIA: INGENIERIA_CIVIL.pdf
PAGINA: 4
TITULO: GEOMETRÍA DESCRIPTIVA
AUTOR: Jorge Nakamura

CONTENIDO:
- LA RECTA.
- EL PLANO.
PRECIO: 65 Bs.

PAGINA: 5
TITULO: HORMIGÓN ARMADO
AUTOR: J. Calavera
CONTENIDO:
- DAÑOS.
PRECIO: 55 Bs. UNIDAD
"""


def _ruta_txt(tmp_path):
    ruta = tmp_path / "c.txt"
    ruta.write_text(TXT, encoding="utf-8")
    return ruta


def test_limpiar_titulo_quita_simbolos_de_los_bordes_pero_no_corrige_palabras():
    assert imp.limpiar_titulo("  | ALGEBRA   lineal ¢ico . - ") == "ALGEBRA lineal ¢ico"


def test_formatear_titulo_pasa_mayusculas_a_oracion_y_respeta_siglas():
    assert imp.formatear_titulo("ÁLGEBRA LINEAL") == "Álgebra lineal"
    assert imp.formatear_titulo("CÁLCULO II") == "Cálculo II"
    assert imp.formatear_titulo("Fundamentos de C++") == "Fundamentos de C++"   # ya trae minúsculas
    assert imp.formatear_titulo("BANCO DE PREGUNTAS Con respuestas TOMO 1") == "Banco de preguntas Con respuestas tomo 1"
    assert imp.formatear_titulo("Banco de preguntas tipo DECO") == "Banco de preguntas tipo DECO"   # sigla corta


def test_leer_precio():
    assert imp.leer_precio("55 Bs.") == Decimal("55.00")
    assert imp.leer_precio("65 Bs. UNIDAD") == Decimal("65.00")
    assert imp.leer_precio("AGOTADO") is None and imp.leer_precio("") is None


def test_stock_por_fama_da_1_2_o_3():
    assert imp.stock_por_fama("Código penal", "Derecho") == 3
    assert imp.stock_por_fama("Álgebra de Baldor", "Matemáticas") == 3
    assert imp.stock_por_fama("Termodinámica", "Física") == 2
    assert imp.stock_por_fama("Soldadura industrial", "Ingeniería de especialidades") == 1


def test_lector_entiende_los_tres_formatos(tmp_path):
    crudo = imp.leer_catalogo(_ruta_txt(tmp_path))
    assert [r["TITULO"] for r in crudo] == ["Álgebra lineal", "Cálculo II", "Cálculo II", "Fábulas de Esopo",
                                            "Solucionario Mecánica de fluidos", "GEOMETRÍA DESCRIPTIVA", "HORMIGÓN ARMADO"]
    assert crudo[0]["contenido"] == ["Matrices", "Determinantes"] and crudo[0]["AUTOR"] == "Ana Autora"
    assert crudo[3]["contenido"] == ["Cuento para niños", "Moraleja"] and crudo[3]["STOCK"] == "2"   # párrafo corrido
    assert crudo[5]["PAGINA"] == "4" and crudo[5]["PRECIO"] == "65 Bs." and crudo[6]["PAGINA"] == "5"  # formato con PAGINA


def test_preparar_categorias_stock_precios_y_omisiones(tmp_path):
    libros, informe = imp.preparar(imp.leer_catalogo(_ruta_txt(tmp_path)))
    por_titulo = {l["titulo"]: l for l in libros}
    assert list(por_titulo) == ["Álgebra lineal", "Cálculo II", "Fábulas de Esopo", "Solucionario Mecánica de fluidos",
                                "Geometría descriptiva", "Hormigón armado"]
    assert {t: l["categoria"] for t, l in por_titulo.items()} == {
        "Álgebra lineal": "Matemáticas", "Cálculo II": "Matemáticas", "Fábulas de Esopo": "Educación infantil",
        "Solucionario Mecánica de fluidos": "Ingeniería de especialidades",
        "Geometría descriptiva": "Ingeniería civil", "Hormigón armado": "Ingeniería civil"}
    assert por_titulo["Álgebra lineal"]["precio"] == Decimal("55.00") and por_titulo["Álgebra lineal"]["autor"] == "Ana Autora"
    assert por_titulo["Álgebra lineal"]["stock"] == 3 and por_titulo["Fábulas de Esopo"]["stock"] == 2
    assert por_titulo["Cálculo II"]["precio"] is None and por_titulo["Cálculo II"]["autor"] is None  # 5 Bs es dudoso
    agotado = por_titulo["Solucionario Mecánica de fluidos"]
    assert agotado["stock"] == 0 and agotado["precio"] is None
    assert por_titulo["Hormigón armado"]["precio"] == Decimal("55.00")
    assert por_titulo["Geometría descriptiva"]["contenido"] == "La recta\nEl plano"
    assert por_titulo["Hormigón armado"]["stock"] in (1, 2, 3)         # sin STOCK: se calcula por fama
    observaciones = " | ".join(f["observacion"] for f in informe)
    assert "precio dudoso" in observaciones and "duplicado" in observaciones and "agotado" in observaciones


def test_importar_crea_libros_y_no_repite(app, tmp_path, monkeypatch):
    monkeypatch.setattr(imp, "RUTA_INFORME", tmp_path / "informe.csv")
    ruta = _ruta_txt(tmp_path)
    assert imp.importar(ruta=ruta) == 6
    assert db.session.query(Libro).filter_by(titulo="Álgebra lineal").one().stock == 3
    assert db.session.query(Libro).filter_by(titulo="Solucionario Mecánica de fluidos").one().stock == 0
    assert imp.importar(ruta=ruta) == 0                      # ya hay libros: no duplica
    assert imp.importar(reemplazar=True, stock=2, ruta=ruta) == 6
    assert db.session.query(Libro).count() == 6
    assert {l.stock for l in db.session.query(Libro).all()} == {2}


def test_catalogo_muestra_consultar_precio_si_no_hay_precio(client, datos):
    libro = db.session.get(Libro, datos["libro"])
    libro.precio_venta, libro.autor = None, None
    db.session.commit()
    texto = client.get(f"/libro/{libro.id}").get_data(as_text=True)
    assert "Consultar precio" in texto and "Autor:" not in texto


def test_no_se_puede_vender_un_libro_sin_precio(datos):
    libro = db.session.get(Libro, datos["libro"])
    libro.precio_venta = None
    db.session.commit()
    with pytest.raises(ventas_service.VentaError):
        ventas_service.registrar_venta(datos["vendedor"], [{"libro_id": libro.id, "cantidad": 1}])


def test_formulario_acepta_autor_vacio_pero_exige_precio(datos):
    base = {"titulo": "Sin autor", "autor": "", "precio_venta": "10", "stock": "0", "categoria_id": datos["categoria"]}
    assert inventario_service.validar_datos_libro(base)["autor"] is None
    for malo in ("", "0"):
        with pytest.raises(ValidacionError):
            inventario_service.validar_datos_libro({**base, "precio_venta": malo})