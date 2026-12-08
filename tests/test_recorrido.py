"""Etapa 5: recorrido final de las páginas públicas y de las zonas restringidas por rol."""
import pytest

from tests.conftest import login


@pytest.mark.parametrize("ruta", [
    "/", "/buscar?q=electronica", "/buscar?q=ELECTRÓNICA", "/buscar?q=calculo", "/buscar?q=a",
    "/buscar?q=zzzinexistente", "/buscar", "/tiendas", "/legal/terminos",
])
def test_paginas_publicas_responden(client, datos, ruta):
    assert client.get(ruta).status_code == 200


def test_categorias_y_ficha_publicas(client, datos):
    assert client.get(f"/categoria/{datos['categoria']}").status_code == 200
    assert client.get(f"/libro/{datos['libro']}").status_code == 200
    assert client.get("/categoria/99999").status_code == 404
    assert client.get("/libro/99999").status_code == 404


def test_busqueda_con_un_caracter_y_sin_resultados_muestran_aviso(client, datos):
    assert "Escriba al menos 2 caracteres" in client.get("/buscar?q=a").get_data(as_text=True)
    assert "No encontramos libros" in client.get("/buscar?q=zzzinexistente").get_data(as_text=True)


ZONA_ADMIN = ["/admin/libros", "/admin/libros/nuevo", "/admin/categorias", "/admin/cuentas",
              "/admin/ventas", "/admin/reportes"]
SOLO_ADMIN = ["/admin/cuentas", "/admin/ventas", "/admin/reportes", "/admin/reportes/csv", "/admin/reportes/pdf"]


def test_visitante_sin_sesion_es_redirigido_en_zonas_privadas(client, datos):
    for ruta in ["/panel/vendedor"] + ZONA_ADMIN:
        assert client.get(ruta).status_code == 302, ruta


def test_panel_del_vendedor_solo_para_vendedor(client, datos):
    login(client, "admin@test.bo", "clave-admin-123")
    assert client.get("/panel/vendedor").status_code == 403
    client.post("/logout")
    login(client, "vendedor@test.bo", "clave-vend-123")
    assert client.get("/panel/vendedor").status_code == 200


def test_vendedor_gestiona_libros_pero_no_ve_reportes_ni_cuentas(client, datos):
    login(client, "vendedor@test.bo", "clave-vend-123")
    for ruta in ("/admin/libros", "/admin/libros/nuevo", "/admin/categorias"):
        assert client.get(ruta).status_code == 200, ruta
    for ruta in SOLO_ADMIN:
        assert client.get(ruta).status_code == 403, ruta


def test_administracion_y_reportes_para_administrador(client, datos):
    login(client, "admin@test.bo", "clave-admin-123")
    for ruta in ZONA_ADMIN + ["/admin/reportes/csv", "/admin/reportes/pdf"]:
        assert client.get(ruta).status_code == 200, ruta
