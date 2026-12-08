import pytest

from app.extensions import db
from app.models import Usuario
from scripts import resetear_clave as rc

from tests.conftest import login


def test_resetear_genera_clave_nueva_guarda_hash_y_permite_entrar(client, datos):
    mensajes = []
    assert rc.ejecutar("admin@test.bo", salida=mensajes.append) == 0
    nueva = mensajes[0].split("Nueva contraseña: ")[1]
    usuario = db.session.query(Usuario).filter_by(correo="admin@test.bo").first()
    assert usuario.contrasena_hash != nueva and usuario.check_password(nueva)
    assert not usuario.check_password("clave-admin-123")
    respuesta = login(client, "admin@test.bo", nueva)
    assert client.get("/admin/libros").status_code == 200


def test_resetear_con_clave_elegida_y_correo_inexistente(app, datos):
    assert rc.ejecutar("vendedor@test.bo", clave="OtraClave99", salida=lambda *_: None) == 0
    assert db.session.query(Usuario).filter_by(correo="vendedor@test.bo").first().check_password("OtraClave99")
    mensajes = []
    assert rc.ejecutar("nadie@test.bo", salida=mensajes.append) == 1 and "No existe" in mensajes[0]
    with pytest.raises(ValueError):
        rc.ejecutar("vendedor@test.bo", clave="corta", salida=lambda *_: None)
