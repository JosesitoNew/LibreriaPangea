"""Etapa 1: campos reales del libro (sin editorial, edición ni descripción; autor opcional)."""
from decimal import Decimal

import pytest

from app.extensions import db
from app.models import Libro
from app.services import ValidacionError, inventario_service
from tests.conftest import login


def _form(datos, **extra):
    base = {"titulo": "Libro sin autor", "precio_venta": "25", "stock": "3", "categoria_id": str(datos["categoria"])}
    return {**base, **extra}


def test_alta_y_edicion_funcionan_sin_autor(client, datos):
    login(client, "admin@test.bo", "clave-admin-123")
    client.post("/admin/libros/nuevo", data=_form(datos), follow_redirects=True)
    libro = db.session.query(Libro).filter_by(titulo="Libro sin autor").one()
    assert libro.autor is None and libro.stock == 3
    client.post(f"/admin/libros/{libro.id}/editar", data=_form(datos, titulo="Libro editado", stock="99"))
    libro = db.session.get(Libro, libro.id)
    assert libro.titulo == "Libro editado" and libro.autor is None
    assert libro.stock == 3  # el stock no se edita desde el formulario


def test_titulo_categoria_y_precio_son_obligatorios(datos):
    base = _form(datos)
    for campo, valor in (("titulo", ""), ("categoria_id", ""), ("precio_venta", ""), ("precio_venta", "0")):
        with pytest.raises(ValidacionError):
            inventario_service.validar_datos_libro({**base, campo: valor})


def test_no_se_piden_editorial_ni_edicion_ni_descripcion(client, datos):
    assert not hasattr(Libro, "editorial") and not hasattr(Libro, "edicion") and not hasattr(Libro, "descripcion")
    login(client, "admin@test.bo", "clave-admin-123")
    formulario = client.get("/admin/libros/nuevo").get_data(as_text=True).lower()
    for campo in ("editorial", "edicion", "edición", "descripcion", "descripción"):
        assert campo not in formulario
    ficha = client.get(f"/libro/{datos['libro']}").get_data(as_text=True).lower()
    for campo in ("editorial", "edición"):
        assert campo not in ficha


def test_ficha_no_muestra_autor_si_esta_vacio(client, datos):
    libro = db.session.get(Libro, datos["libro"])
    assert "Autor:" in client.get(f"/libro/{libro.id}").get_data(as_text=True)
    libro.autor = None
    db.session.commit()
    texto = client.get(f"/libro/{libro.id}").get_data(as_text=True)
    assert "Autor:" not in texto and "55.00 Bs." in texto and "Disponible" in texto


def test_ficha_muestra_el_contenido_por_lineas(client, datos):
    libro = db.session.get(Libro, datos["libro"])
    libro.contenido = "Matrices\nDeterminantes"
    db.session.commit()
    texto = client.get(f"/libro/{libro.id}").get_data(as_text=True)
    assert "Matrices\nDeterminantes" in texto  # los saltos se respetan con white-space: pre-line


def test_ficha_sin_contenido_no_muestra_la_seccion(client, datos):
    texto = client.get(f"/libro/{datos['agotado']}").get_data(as_text=True)
    assert "Contenido" not in texto and "No disponible" in texto and "120.00 Bs." in texto
