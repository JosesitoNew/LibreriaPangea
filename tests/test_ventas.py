"""Pruebas de registro de ventas: casos CB-01, CB-02 y CB-03 del documento."""
import pytest

from app.extensions import db
from app.models import DetalleVenta, Libro, MovimientoInventario, Venta
from app.services import ventas_service
from app.services.ventas_service import VentaError
from tests.conftest import login


def test_cb01_venta_valida_descuenta_stock_y_registra_movimiento(datos):
    venta = ventas_service.registrar_venta(datos["vendedor"], [{"libro_id": datos["libro"], "cantidad": 2}])
    libro = db.session.get(Libro, datos["libro"])
    assert libro.stock == 3
    assert venta.total == libro.precio_venta * 2
    detalle = db.session.query(DetalleVenta).filter_by(venta_id=venta.id).one()
    assert detalle.precio_unitario == libro.precio_venta and detalle.cantidad == 2
    movimiento = db.session.query(MovimientoInventario).filter_by(tipo="salida").one()
    assert movimiento.cantidad == 2 and movimiento.venta_id == venta.id


def test_cb02_venta_sin_stock_suficiente_se_rechaza_sin_cambios(datos):
    with pytest.raises(VentaError) as error:
        ventas_service.registrar_venta(datos["vendedor"], [{"libro_id": datos["libro"], "cantidad": 6}])
    assert "Disponibles: 5" in str(error.value)
    assert db.session.get(Libro, datos["libro"]).stock == 5
    assert db.session.query(Venta).count() == 0


@pytest.mark.parametrize("cantidad", [0, -1])
def test_cb03_cantidad_cero_o_negativa_se_rechaza(datos, cantidad):
    with pytest.raises(VentaError):
        ventas_service.registrar_venta(datos["vendedor"], [{"libro_id": datos["libro"], "cantidad": cantidad}])
    assert db.session.get(Libro, datos["libro"]).stock == 5


def test_venta_es_todo_o_nada_si_una_linea_falla(datos):
    """Si el segundo libro no tiene stock, el primero NO debe quedar descontado."""
    items = [
        {"libro_id": datos["libro"], "cantidad": 2},
        {"libro_id": datos["agotado"], "cantidad": 1},
    ]
    with pytest.raises(VentaError):
        ventas_service.registrar_venta(datos["vendedor"], items)
    assert db.session.get(Libro, datos["libro"]).stock == 5
    assert db.session.query(MovimientoInventario).count() == 0


def test_venta_sin_lineas_se_rechaza(datos):
    with pytest.raises(VentaError):
        ventas_service.registrar_venta(datos["vendedor"], [])


def test_panel_vendedor_registra_venta_por_formulario(client, datos):
    login(client, "vendedor@test.bo", "clave-vend-123")
    respuesta = client.post("/panel/vendedor/venta", data={
        "libro_id": [str(datos["libro"]), ""], "cantidad": ["1", "1"],
    }, follow_redirects=True)
    assert respuesta.status_code == 200
    assert "Venta registrada correctamente" in respuesta.get_data(as_text=True)
    assert db.session.get(Libro, datos["libro"]).stock == 4


def test_panel_vendedor_muestra_error_sin_stock(client, datos):
    login(client, "vendedor@test.bo", "clave-vend-123")
    respuesta = client.post("/panel/vendedor/venta", data={
        "libro_id": [str(datos["agotado"])], "cantidad": ["1"],
    }, follow_redirects=True)
    assert "No hay suficientes ejemplares" in respuesta.get_data(as_text=True)


def test_panel_vendedor_muestra_buscador_y_venta_actual_sin_listas_fijas(client, datos):
    login(client, "vendedor@test.bo", "clave-vend-123")
    html = client.get("/panel/vendedor").get_data(as_text=True)
    assert 'id="venta-buscar"' in html and 'id="venta-confirmar"' in html and 'id="venta-datos"' in html
    assert "Seleccione un libro" not in html


def test_buscador_y_cuenta_solo_en_la_pagina_inicial(client, datos):
    inicio = client.get("/").get_data(as_text=True)
    assert 'role="search"' in inicio and "Iniciar sesión" in inicio
    tiendas = client.get("/tiendas").get_data(as_text=True)
    assert 'role="search"' not in tiendas and "Volver al inicio" in tiendas


def test_panel_vendedor_es_una_sola_seccion_e_incluye_agotados_para_consultar(client, datos):
    login(client, "vendedor@test.bo", "clave-vend-123")
    html = client.get("/panel/vendedor").get_data(as_text=True)
    assert "Consultar libro y stock" not in html and html.count("titulo-seccion") == 1
    assert "C\\u00e1lculo de una variable" in html      # agotado: se puede consultar, pero no añadir (lo bloquea venta.js y el servidor)


def test_admin_libros_busca_por_titulo_autor_y_sin_tildes(client, datos):
    login(client, "admin@test.bo", "clave-admin-123")
    html = client.get("/admin/libros?q=calculo").get_data(as_text=True)
    cuerpo = html.split("<tbody>")[1].split("</tbody>")[0]
    assert "Cálculo de una variable" in cuerpo and "Fundamentos de programación" not in cuerpo
    assert "1 resultado" in html
    cuerpo = client.get("/admin/libros?q=Autor de prueba").get_data(as_text=True).split("<tbody>")[1].split("</tbody>")[0]
    assert "Fundamentos de programación" in cuerpo
    sin = client.get("/admin/libros?q=zzzz").get_data(as_text=True)
    assert "No hay libros que coincidan" in sin


def test_admin_libros_tiene_buscador_en_la_lista_de_movimientos(client, datos):
    login(client, "admin@test.bo", "clave-admin-123")
    html = client.get("/admin/libros").get_data(as_text=True)
    assert 'data-filtrar-select="mov-libro"' in html and 'id="mov-libro"' in html
