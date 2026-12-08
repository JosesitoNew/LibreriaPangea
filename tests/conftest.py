"""Datos de prueba comunes. Cada prueba usa una base de datos SQLite en memoria, limpia."""
from decimal import Decimal

import pytest

from app import create_app
from app.extensions import db
from app.models import Categoria, Libro, Usuario
from config import TestConfig


@pytest.fixture
def app():
    aplicacion = create_app(TestConfig)
    with aplicacion.app_context():
        db.create_all()
        yield aplicacion
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def datos(app):
    """Categoría, cuentas (administrador, vendedor activo, vendedor inactivo) y libros con y sin stock."""
    categoria = Categoria(nombre="Electrónica y programación", destacada=True)
    otra = Categoria(nombre="Matemáticas", destacada=False)
    db.session.add_all([categoria, otra])
    db.session.flush()

    admin = Usuario(nombre="Admin", correo="admin@test.bo", rol="administrador", activo=True)
    admin.set_password("clave-admin-123")
    vendedor = Usuario(nombre="Vendedor", correo="vendedor@test.bo", rol="vendedor", activo=True)
    vendedor.set_password("clave-vend-123")
    inactivo = Usuario(nombre="Nuevo", correo="nuevo@test.bo", rol="vendedor", activo=False)
    inactivo.set_password("clave-nueva-123")
    db.session.add_all([admin, vendedor, inactivo])

    libro = Libro(titulo="Fundamentos de programación en C++", autor="Autor de prueba",
                  contenido="Contenido de prueba", precio_venta=Decimal("55.00"), stock=5,
                  destacado=True, activo=True, categoria_id=categoria.id)
    agotado = Libro(titulo="Cálculo de una variable", autor="Autora de prueba",
                    precio_venta=Decimal("120.00"), stock=0, activo=True, categoria_id=otra.id)
    db.session.add_all([libro, agotado])
    db.session.commit()
    return {
        "categoria": categoria.id, "otra": otra.id,
        "admin": admin.id, "vendedor": vendedor.id, "inactivo": inactivo.id,
        "libro": libro.id, "agotado": agotado.id,
    }


def login(client, correo, clave):
    return client.post("/login", data={"correo": correo, "contrasena": clave}, follow_redirects=False)
