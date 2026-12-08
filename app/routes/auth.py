"""Inicio de sesión, cierre de sesión, solicitud de cuenta e inicio con Google (RF-01, RF-02)."""
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user

from app.extensions import oauth
from app.services import ValidacionError, auth_service

bp = Blueprint("auth", __name__)

MENSAJES = {
    auth_service.RESULTADO_GENERICA: "Correo o contraseña incorrectos. Revise sus datos e intente de nuevo.",
    auth_service.RESULTADO_INACTIVA: "Su cuenta aún no fue activada. El administrador le confirmará cuando esté lista.",
    auth_service.RESULTADO_BLOQUEADA: "Cuenta bloqueada temporalmente por varios intentos fallidos. Intente más tarde.",
    auth_service.RESULTADO_GOOGLE_SIN_CUENTA: "Esta cuenta de Google no tiene un acceso activo. Cree una cuenta o use su correo y contraseña.",
}


def _destino_por_rol(usuario):
    if usuario.es_administrador:
        return url_for("inventario.libros")
    if usuario.rol == "vendedor":
        return url_for("ventas.panel")
    return url_for("catalogo.inicio")


def _siguiente_seguro(valor):
    """Solo se permiten rutas internas (evita redirecciones a otros sitios)."""
    if valor and valor.startswith("/") and not valor.startswith("//"):
        return valor
    return None


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(_destino_por_rol(current_user))
    if request.method == "POST":
        usuario, resultado = auth_service.autenticar(
            request.form.get("correo", ""), request.form.get("contrasena", "")
        )
        if usuario is not None:
            login_user(usuario, remember=False)
            return redirect(_siguiente_seguro(request.args.get("next")) or _destino_por_rol(usuario))
        flash(MENSAJES.get(resultado, MENSAJES[auth_service.RESULTADO_GENERICA]), "error")
    return render_template("auth/login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    logout_user()
    flash("Sesión cerrada correctamente.", "exito")
    return redirect(url_for("catalogo.inicio"))


@bp.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        if request.form.get("contrasena", "") != request.form.get("confirmar", ""):
            flash("Las contraseñas no coinciden.", "error")
        else:
            try:
                auth_service.crear_solicitud(
                    request.form.get("nombre", ""),
                    request.form.get("correo", ""),
                    request.form.get("contrasena", ""),
                )
            except ValidacionError as error:
                flash(str(error), "error")
            else:
                flash("Cuenta creada. Ya puede iniciar sesión y ver el catálogo.", "exito")
                return redirect(url_for("auth.login"))
    return render_template("auth/registro.html")


@bp.route("/login/google")
def google_login():
    cliente = oauth.create_client("google")
    if cliente is None:
        flash("El inicio con Google no está configurado en este servidor. Use correo y contraseña.", "aviso")
        return redirect(url_for("auth.login"))
    return cliente.authorize_redirect(url_for("auth.google_callback", _external=True))


@bp.route("/login/google/callback")
def google_callback():
    cliente = oauth.create_client("google")
    if cliente is None:
        return redirect(url_for("auth.login"))
    token = cliente.authorize_access_token()
    info = token.get("userinfo") or cliente.userinfo(token=token)
    if not info.get("email") or not info.get("email_verified", False):
        flash("Google no confirmó el correo de esta cuenta.", "error")
        return redirect(url_for("auth.login"))
    usuario, resultado = auth_service.autenticar_google(info["email"])
    if usuario is None:
        flash(MENSAJES.get(resultado, MENSAJES[auth_service.RESULTADO_GOOGLE_SIN_CUENTA]), "error")
        return redirect(url_for("auth.login"))
    login_user(usuario, remember=False)
    return redirect(_destino_por_rol(usuario))
