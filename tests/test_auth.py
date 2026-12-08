"""Pruebas de cuentas y acceso: casos CB-04, CB-06, CN-06 a CN-09 y CN-14 del documento."""
from datetime import datetime, timedelta

import pytest

from app.extensions import db
from app.models import Usuario
from app.services import ValidacionError, auth_service
from tests.conftest import login


def test_cb04_activar_cuenta_inexistente_da_error_sin_cambios(datos):
    with pytest.raises(ValidacionError, match="no existe"):
        auth_service.cambiar_activacion(999999, True)
    assert db.session.query(Usuario).filter_by(activo=True).count() == 2


def test_cn06_registro_crea_cuenta_de_usuario_que_solo_visualiza(client):
    respuesta = client.post("/registro", data={
        "nombre": "Ana Pérez", "correo": "ana@test.bo",
        "contrasena": "clave-segura-1", "confirmar": "clave-segura-1",
    }, follow_redirects=True)
    assert "Cuenta creada" in respuesta.get_data(as_text=True)
    cuenta = db.session.query(Usuario).filter_by(correo="ana@test.bo").one()
    assert cuenta.activo is True and cuenta.rol == "usuario"
    assert cuenta.puede_gestionar_catalogo is False


def test_registro_rechaza_correo_repetido_y_clave_corta(client, datos):
    corta = auth_service.crear_solicitud
    with pytest.raises(ValidacionError):
        corta("Otra", "nuevo@test.bo", "clave-segura-1")
    with pytest.raises(ValidacionError):
        corta("Otra", "otra@test.bo", "corta")


def test_cn07_cuenta_inactiva_no_inicia_sesion(client, datos):
    respuesta = login(client, "nuevo@test.bo", "clave-nueva-123")
    assert respuesta.status_code == 200
    assert "aún no fue activada" in respuesta.get_data(as_text=True)


def test_cn08_credenciales_correctas_llevan_al_panel(client, datos):
    respuesta = login(client, "vendedor@test.bo", "clave-vend-123")
    assert respuesta.status_code == 302
    assert respuesta.location.endswith("/panel/vendedor")


def test_cn08_administrador_va_al_panel_de_libros(client, datos):
    respuesta = login(client, "admin@test.bo", "clave-admin-123")
    assert respuesta.location.endswith("/admin/libros")


def test_cn09_contrasena_incorrecta_mensaje_generico(client, datos):
    respuesta = login(client, "vendedor@test.bo", "mala-clave")
    texto = respuesta.get_data(as_text=True)
    assert "Correo o contraseña incorrectos" in texto
    respuesta_correo_inexistente = login(client, "nadie@test.bo", "mala-clave")
    assert "Correo o contraseña incorrectos" in respuesta_correo_inexistente.get_data(as_text=True)


def test_bloqueo_tras_cinco_intentos_fallidos(client, datos):
    for _ in range(5):
        login(client, "vendedor@test.bo", "mala-clave")
    respuesta = login(client, "vendedor@test.bo", "clave-vend-123")
    assert "bloqueada temporalmente" in respuesta.get_data(as_text=True)
    cuenta = db.session.query(Usuario).filter_by(correo="vendedor@test.bo").one()
    assert cuenta.bloqueado_hasta > datetime.now()


def test_bloqueo_expira_y_permite_entrar(client, datos):
    for _ in range(5):
        login(client, "vendedor@test.bo", "mala-clave")
    cuenta = db.session.query(Usuario).filter_by(correo="vendedor@test.bo").one()
    cuenta.bloqueado_hasta = datetime.now() - timedelta(minutes=1)
    db.session.commit()
    assert login(client, "vendedor@test.bo", "clave-vend-123").status_code == 302


def test_cb06_cajero_no_puede_entrar_a_cuentas_ni_reportes(client, datos):
    login(client, "vendedor@test.bo", "clave-vend-123")
    assert client.get("/admin/libros").status_code == 200       # el cajero sí gestiona libros
    assert client.get("/admin/categorias").status_code == 200
    assert client.get("/admin/cuentas").status_code == 403
    assert client.get("/admin/reportes").status_code == 403
    assert client.get("/admin/ventas").status_code == 403


def test_cn14_sin_sesion_redirige_al_inicio_de_sesion(client, datos):
    respuesta = client.get("/panel/vendedor")
    assert respuesta.status_code == 302
    assert "/login" in respuesta.location


def test_administrador_activa_cuenta_por_http(client, datos):
    login(client, "admin@test.bo", "clave-admin-123")
    client.post(f"/admin/cuentas/{datos['inactivo']}/activo/1")
    assert db.session.get(Usuario, datos["inactivo"]).activo is True
    assert login(client, "nuevo@test.bo", "clave-nueva-123").status_code == 302


def test_logout_requiere_post_y_cierra_sesion(client, datos):
    login(client, "vendedor@test.bo", "clave-vend-123")
    assert client.get("/logout").status_code == 405
    client.post("/logout")
    assert client.get("/panel/vendedor").status_code == 302


def test_inicio_google_sin_configurar_avisa(client, datos):
    respuesta = client.get("/login/google", follow_redirects=True)
    assert "no está configurado" in respuesta.get_data(as_text=True)
