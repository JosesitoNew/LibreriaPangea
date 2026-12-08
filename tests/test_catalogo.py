"""Pruebas del catálogo público (sin cuenta): casos CN-01 a CN-05 del documento y secciones de inicio."""
from urllib.parse import unquote

from app.extensions import db
from app.models import Libro


def test_cn01_busqueda_por_titulo_muestra_el_libro(client, datos):
    texto = client.get("/buscar?q=Fundamentos").get_data(as_text=True)
    assert "Fundamentos de programación en C++" in texto and "55.00 Bs." in texto


def test_cn02_busqueda_por_autor(client, datos):
    texto = client.get("/buscar?q=Autora").get_data(as_text=True)
    assert "Cálculo de una variable" in texto
    assert "No disponible" in texto


def test_cn03_busqueda_sin_coincidencias(client, datos):
    texto = client.get("/buscar?q=zzzinexistente").get_data(as_text=True)
    assert "No encontramos libros con ese texto" in texto


def test_busqueda_de_un_solo_caracter_avisa(client, datos):
    assert "Escriba al menos 2 caracteres" in client.get("/buscar?q=a").get_data(as_text=True)


def test_busqueda_trata_el_comodin_como_texto(client, datos):
    """El símbolo % no debe buscar todo: se trata como texto literal."""
    texto = client.get("/buscar?q=%25%25").get_data(as_text=True)
    assert "No encontramos libros" in texto


def test_cn04_detalle_muestra_datos_del_libro(client, datos):
    texto = client.get(f"/libro/{datos['libro']}").get_data(as_text=True)
    assert "Contenido de prueba" in texto and "Autor de prueba" in texto
    assert "Consultar por WhatsApp" in texto


def test_cn05_boton_whatsapp_usa_enlace_wa_me_con_el_libro(client, datos):
    texto = client.get(f"/libro/{datos['libro']}").get_data(as_text=True)
    assert "https://wa.me/59170197001?text=" in texto
    enlace = texto.split("https://wa.me/59170197001?text=")[1].split('"')[0]
    assert "Fundamentos de programación en C++" in unquote(enlace.replace("+", " "))


def test_libro_inactivo_no_se_muestra(client, datos):
    libro = db.session.get(Libro, datos["libro"])
    libro.activo = False
    db.session.commit()
    assert client.get(f"/libro/{datos['libro']}").status_code == 404
    assert "Fundamentos de programación" not in client.get("/buscar?q=Fundamentos").get_data(as_text=True)


def test_inicio_muestra_destacados_y_menu_de_categorias(client, datos):
    texto = client.get("/").get_data(as_text=True)
    assert "Productos destacados" in texto and "Categorías destacadas" in texto
    assert "Electrónica y programación" in texto  # las mayúsculas se aplican con CSS
    assert "La mejor variedad en libros" in texto


def test_tiendas_muestra_pasos_y_ambas_direcciones(client, datos):
    texto = client.get("/tiendas").get_data(as_text=True)
    for paso in ["Elige tu libro", "Consulta por WhatsApp", "Recibe tu pedido"]:
        assert paso in texto
    assert "Av. Sucre B, esq. calle 8" in texto and "Obispo Cárdenas" in texto


def test_legal_muestra_marcador_de_pendiente(client, datos):
    texto = client.get("/legal/terminos").get_data(as_text=True)
    assert "[Completar]" in texto
    assert client.get("/legal/inexistente").status_code == 404


def test_pagina_no_encontrada_responde_404(client, datos):
    respuesta = client.get("/ruta-que-no-existe")
    assert respuesta.status_code == 404
    assert "Página no encontrada" in respuesta.get_data(as_text=True)


# ---------- Etapa 3: búsqueda sin distinguir tildes ni mayúsculas ----------
import pytest


@pytest.mark.parametrize("consulta,esperado", [
    ("electronica", "Fundamentos de programación"),   # categoría «Electrónica y programación»
    ("ELECTRÓNICA", "Fundamentos de programación"),
    ("calculo", "Cálculo de una variable"),            # título con tilde
    ("Autora", "Cálculo de una variable"),             # autor
    ("PROGRAMACION en c++", "Fundamentos de programación"),
])
def test_busqueda_ignora_tildes_y_mayusculas(client, datos, consulta, esperado):
    assert esperado in client.get(f"/buscar?q={consulta}").get_data(as_text=True)


def test_busqueda_sin_resultados_con_tildes(client, datos):
    texto = client.get("/buscar?q=quimica").get_data(as_text=True)
    assert "Fundamentos de programación" not in texto and "Cálculo de una variable" not in texto


# ---------- Etapa 4: portadas visibles, portada por defecto, menú y libros inactivos ----------
import re
from decimal import Decimal

from app.extensions import db
from app.models import Libro

DEFECTO = "img/libros/portada_default.png"


def test_portada_se_ve_en_inicio_categoria_busqueda_y_ficha(client, datos):
    libro = db.session.get(Libro, datos["libro"])
    libro.imagen = "img/libros/fundamentos-c.png"
    db.session.commit()
    paginas = ["/", f"/categoria/{datos['categoria']}", "/buscar?q=Fundamentos", f"/libro/{libro.id}"]
    for ruta in paginas:
        assert "/static/img/libros/fundamentos-c.png" in client.get(ruta).get_data(as_text=True), ruta


def test_libro_sin_imagen_usa_la_portada_por_defecto(client, datos):
    for ruta in (f"/categoria/{datos['otra']}", "/buscar?q=Calculo", f"/libro/{datos['agotado']}"):
        assert f"/static/{DEFECTO}" in client.get(ruta).get_data(as_text=True), ruta


def _total_en_menu(texto, nombre):
    patron = rf"<span>{re.escape(nombre)}</span>\s*<span class=\"menu-categorias__total\">(\d+)</span>"
    return int(re.search(patron, texto).group(1))


def test_menu_cuenta_solo_libros_activos_y_los_inactivos_no_aparecen(client, datos):
    db.session.add_all([
        Libro(titulo="Segundo activo", precio_venta=Decimal("10"), stock=1, activo=True,
              destacado=True, categoria_id=datos["categoria"]),
        Libro(titulo="Libro inactivo oculto", precio_venta=Decimal("10"), stock=1, activo=False,
              destacado=True, categoria_id=datos["categoria"]),
    ])
    db.session.commit()
    inicio = client.get("/").get_data(as_text=True)
    assert _total_en_menu(inicio, "Electrónica y programación") == 2
    assert _total_en_menu(inicio, "Matemáticas") == 1
    for ruta in ("/", f"/categoria/{datos['categoria']}", "/buscar?q=inactivo", "/buscar?q=oculto"):
        assert "Libro inactivo oculto" not in client.get(ruta).get_data(as_text=True), ruta
    inactivo = db.session.query(Libro).filter_by(titulo="Libro inactivo oculto").one()
    assert client.get(f"/libro/{inactivo.id}").status_code == 404


# ---------- «No disponible» visible en todas partes y botones ----------
def test_libro_sin_stock_dice_no_disponible_en_todos_los_listados(client, datos):
    for ruta in ("/", f"/categoria/{datos['otra']}", "/buscar?q=Calculo", f"/libro/{datos['agotado']}"):
        texto = client.get(ruta).get_data(as_text=True)
        if "Cálculo de una variable" not in texto:
            continue                      # el libro no aparece en esa página (p. ej. otra categoría)
        assert "tarjeta-libro--no-disponible" in texto or "aviso-no-disponible" in texto, ruta
        assert "No disponible" in texto, ruta
    ficha = client.get(f"/libro/{datos['agotado']}").get_data(as_text=True)
    assert "no está disponible por el momento" in ficha and "Consultar por WhatsApp" not in ficha
    assert "Preguntar si volverá a llegar" in ficha and "no%20disponible" in ficha


def test_libro_con_stock_tiene_boton_de_whatsapp_y_ver_mas(client, datos):
    texto = client.get("/buscar?q=Fundamentos").get_data(as_text=True)
    assert "boton--whatsapp" in texto and "Consultar por WhatsApp" in texto and "Ver más" in texto
    assert "tarjeta-libro--no-disponible" not in texto


def test_al_vender_el_ultimo_ejemplar_pasa_a_no_disponible(client, datos):
    libro = db.session.get(Libro, datos["libro"])
    libro.stock = 0
    db.session.commit()
    texto = client.get(f"/libro/{libro.id}").get_data(as_text=True)
    assert "No disponible" in texto and "Disponible</p>" not in texto
