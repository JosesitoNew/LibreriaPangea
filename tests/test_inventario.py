"""Pruebas de administración de inventario: CN-12, destacados, movimientos y subida de imágenes."""
from decimal import Decimal
from io import BytesIO

import pytest
from werkzeug.datastructures import FileStorage

from app.extensions import db
from app.models import Categoria, Libro
from app.services import ValidacionError, archivos, inventario_service
from tests.conftest import login

DATOS_VALIDOS = {"titulo": "Libro nuevo", "autor": "Autor", "precio_venta": "30.00", "stock": "2", "categoria_id": None}


def _datos(categoria_id, **cambios):
    return {**DATOS_VALIDOS, "categoria_id": categoria_id, **cambios}


def test_cn12_precio_cero_se_rechaza(datos):
    with pytest.raises(ValidacionError, match="mayor que cero"):
        inventario_service.crear_libro(_datos(datos["categoria"], precio_venta="0"))


def test_precio_no_numerico_y_stock_negativo_se_rechazan(datos):
    with pytest.raises(ValidacionError):
        inventario_service.crear_libro(_datos(datos["categoria"], precio_venta="abc"))
    with pytest.raises(ValidacionError, match="negativo"):
        inventario_service.crear_libro(_datos(datos["categoria"], stock="-3"))


def test_titulo_obligatorio(datos):
    with pytest.raises(ValidacionError, match="obligatorio"):
        inventario_service.crear_libro(_datos(datos["categoria"], titulo="   "))


def test_crear_libro_valido(app, datos):
    libro = inventario_service.crear_libro(_datos(datos["categoria"]))
    assert libro.id and libro.precio_venta == Decimal("30.00") and libro.stock == 2


def test_no_se_puede_editar_el_stock_directamente(datos):
    libro = db.session.get(Libro, datos["libro"])
    inventario_service.actualizar_libro(libro, _datos(datos["categoria"], stock="999"))
    assert libro.stock == 5


def test_maximo_seis_libros_destacados(datos):
    for i in range(5):
        otro = Libro(titulo=f"Extra {i}", autor="A", precio_venta=Decimal("10"), stock=1,
                     activo=True, categoria_id=datos["categoria"])
        db.session.add(otro)
    db.session.commit()
    for libro in db.session.query(Libro).filter(Libro.destacado.is_(False)).all():
        if libro.id != datos["libro"]:
            libro.destacado = False
    db.session.commit()
    libros = db.session.query(Libro).limit(7).all()
    for libro in libros[:6]:
        libro.destacado = False
    db.session.commit()
    for libro in libros[:6]:
        inventario_service.alternar_destacado_libro(libro)
    with pytest.raises(ValidacionError, match="Ya hay 6"):
        inventario_service.alternar_destacado_libro(libros[6])


def test_maximo_tres_categorias_destacadas(datos):
    cats = [Categoria(nombre=f"Cat {i}") for i in range(4)]
    db.session.add_all(cats)
    db.session.commit()
    # La carga de prueba ya tiene una categoría destacada: sólo caben dos más.
    for cat in cats[:2]:
        inventario_service.alternar_destacado_categoria(cat)
    with pytest.raises(ValidacionError, match="Ya hay 3"):
        inventario_service.alternar_destacado_categoria(cats[2])


def test_entrada_suma_stock(datos):
    inventario_service.registrar_movimiento(datos["libro"], datos["admin"], "entrada", 10)
    assert db.session.get(Libro, datos["libro"]).stock == 15


def test_ajuste_no_puede_dejar_stock_negativo(datos):
    with pytest.raises(ValidacionError, match="negativo"):
        inventario_service.registrar_movimiento(datos["libro"], datos["admin"], "ajuste", -6)
    assert db.session.get(Libro, datos["libro"]).stock == 5


def test_ajuste_resta_stock_cuando_es_valido(datos):
    inventario_service.registrar_movimiento(datos["libro"], datos["admin"], "ajuste", -2)
    assert db.session.get(Libro, datos["libro"]).stock == 3


def test_salida_manual_no_permitida(datos):
    with pytest.raises(ValidacionError, match="venta"):
        inventario_service.registrar_movimiento(datos["libro"], datos["admin"], "salida", 1)


def test_archivo_con_extension_no_permitida_se_rechaza(app):
    with app.test_request_context():
        archivo = FileStorage(stream=BytesIO(b"x"), filename="virus.exe")
        with pytest.raises(ValidacionError, match="PNG, JPG o WEBP"):
            archivos.guardar_imagen(archivo, "libros")


def test_administrador_crea_libro_por_formulario(client, datos):
    login(client, "admin@test.bo", "clave-admin-123")
    respuesta = client.post("/admin/libros/nuevo", data={
        "titulo": "Desde formulario", "autor": "Autor", "precio_venta": "0",
        "stock": "1", "categoria_id": str(datos["categoria"]),
    }, follow_redirects=True)
    assert "mayor que cero" in respuesta.get_data(as_text=True)
    assert db.session.query(Libro).filter_by(titulo="Desde formulario").count() == 0
