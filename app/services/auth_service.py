"""Cuentas de usuario: solicitud de registro, activación, inicio de sesión y bloqueo por intentos."""
from datetime import datetime, timedelta

from flask import current_app

from app.extensions import db
from app.models import Usuario
from app.services import ValidacionError

RESULTADO_OK = "ok"
RESULTADO_GENERICA = "generica"
RESULTADO_INACTIVA = "inactiva"
RESULTADO_BLOQUEADA = "bloqueada"
RESULTADO_GOOGLE_SIN_CUENTA = "google_sin_cuenta"


def crear_solicitud(nombre: str, correo: str, password: str) -> Usuario:
    """Crea una cuenta de rol «usuario» (solo visualiza), activa de inmediato. El administrador puede ascenderla a cajero."""
    nombre = (nombre or "").strip()
    correo = (correo or "").strip().lower()
    if not nombre or len(nombre) > 100:
        raise ValidacionError("Escriba su nombre completo (hasta 100 caracteres).")
    if "@" not in correo or "." not in correo.split("@")[-1] or len(correo) > 120:
        raise ValidacionError("Escriba un correo electrónico válido.")
    if len(password or "") < 8:
        raise ValidacionError("La contraseña debe tener al menos 8 caracteres.")
    if db.session.query(Usuario).filter_by(correo=correo).first():
        raise ValidacionError("Ya existe una cuenta con ese correo.")
    usuario = Usuario(nombre=nombre, correo=correo, rol="usuario", activo=True)
    usuario.set_password(password)
    db.session.add(usuario)
    db.session.commit()
    return usuario


def cambiar_activacion(usuario_id: int, activo: bool) -> Usuario:
    """El administrador activa o desactiva una cuenta de vendedor (RF-04, caso CB-04)."""
    usuario = db.session.get(Usuario, usuario_id)
    if usuario is None:
        raise ValidacionError("El usuario no existe. No se realizaron cambios.")
    if usuario.es_administrador:
        raise ValidacionError("Las cuentas de administrador no se activan desde este módulo.")
    usuario.activo = bool(activo)
    if activo:
        usuario.intentos_fallidos = 0
        usuario.bloqueado_hasta = None
    db.session.commit()
    return usuario


ROLES_ASIGNABLES = ("usuario", "vendedor")


def cambiar_rol(usuario_id: int, rol: str) -> Usuario:
    """El administrador convierte una cuenta en usuario (solo ver) o cajero (añade y edita)."""
    usuario = db.session.get(Usuario, usuario_id)
    if usuario is None:
        raise ValidacionError("El usuario no existe. No se realizaron cambios.")
    if usuario.es_administrador:
        raise ValidacionError("El rol de un administrador no se cambia desde este módulo.")
    if rol not in ROLES_ASIGNABLES:
        raise ValidacionError("Rol no válido.")
    usuario.rol = rol
    db.session.commit()
    return usuario


def autenticar(correo: str, password: str):
    """Devuelve (usuario, resultado). Mensajes genéricos para no revelar qué correos existen."""
    correo = (correo or "").strip().lower()
    usuario = db.session.query(Usuario).filter_by(correo=correo).first()
    if usuario is None:
        return None, RESULTADO_GENERICA
    ahora = datetime.now()
    if usuario.bloqueado_hasta and ahora < usuario.bloqueado_hasta:
        return None, RESULTADO_BLOQUEADA
    if not usuario.check_password(password or ""):
        usuario.intentos_fallidos += 1
        if usuario.intentos_fallidos >= current_app.config["MAX_INTENTOS_FALLIDOS"]:
            usuario.bloqueado_hasta = ahora + timedelta(minutes=current_app.config["MINUTOS_BLOQUEO"])
            usuario.intentos_fallidos = 0
        db.session.commit()
        return None, RESULTADO_GENERICA
    if not usuario.activo:
        return None, RESULTADO_INACTIVA
    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta = None
    db.session.commit()
    return usuario, RESULTADO_OK


def autenticar_google(correo: str):
    """Inicio con Google: solo entra una cuenta activa con el mismo correo verificado."""
    correo = (correo or "").strip().lower()
    usuario = db.session.query(Usuario).filter_by(correo=correo).first()
    if usuario is None or not usuario.activo:
        return None, RESULTADO_GOOGLE_SIN_CUENTA
    usuario.intentos_fallidos = 0
    db.session.commit()
    return usuario, RESULTADO_OK
