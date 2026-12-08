"""Control de acceso por rol (RBAC): vendedor y administrador."""
from functools import wraps

from flask import abort
from flask_login import current_user, login_required


def rol_requerido(*roles):
    """Exige sesión iniciada y un rol permitido. Sin sesión redirige a inicio de sesión; con otro rol responde 403."""
    def decorador(funcion):
        @wraps(funcion)
        @login_required
        def envoltura(*args, **kwargs):
            if current_user.rol not in roles:
                abort(403)
            return funcion(*args, **kwargs)
        return envoltura
    return decorador
