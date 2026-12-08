"""Resetea la contraseña de una cuenta y muestra la nueva UNA sola vez (se guarda solo su hash).

Uso (desde la carpeta del proyecto, con el entorno virtual activado):
    python scripts/resetear_clave.py                      # cuenta admin@pangea.bo, clave aleatoria
    python scripts/resetear_clave.py vendedor@pangea.bo   # otra cuenta
    python scripts/resetear_clave.py --todas              # todas las cuentas, cada una con su clave
    python scripts/resetear_clave.py --listar             # solo muestra las cuentas existentes
    python scripts/resetear_clave.py admin@pangea.bo --clave MiClave123   # elegir la clave (mínimo 8 caracteres)
"""
import argparse
import secrets
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

CORREO_POR_DEFECTO = "admin@pangea.bo"
LARGO_MINIMO = 8


def resetear(usuario, clave=None):
    """Guarda el hash de una clave nueva (aleatoria si no se da) y la devuelve."""
    from app.extensions import db

    clave = clave or secrets.token_urlsafe(10)
    if len(clave) < LARGO_MINIMO:
        raise ValueError(f"La contraseña debe tener al menos {LARGO_MINIMO} caracteres.")
    usuario.set_password(clave)
    usuario.activo = True            # una cuenta desactivada no podría entrar aunque la clave sea correcta
    db.session.commit()
    return clave


def ejecutar(correo=None, todas=False, listar=False, clave=None, salida=print):
    from app.extensions import db
    from app.models import Usuario

    cuentas = db.session.query(Usuario).order_by(Usuario.id).all()
    if listar:
        for u in cuentas:
            salida(f"{u.correo}  (rol {u.rol}, {'activa' if u.activo else 'desactivada'})")
        return 0
    if todas:
        elegidas = cuentas
    else:
        correo = (correo or CORREO_POR_DEFECTO).strip().lower()
        elegidas = [u for u in cuentas if u.correo.lower() == correo]
        if not elegidas:
            salida(f"No existe la cuenta {correo}. Cuentas disponibles:")
            for u in cuentas:
                salida(f"  {u.correo} (rol {u.rol})")
            return 1
    for u in elegidas:
        nueva = resetear(u, clave if not todas else None)
        salida(f"Cuenta: {u.correo} (rol {u.rol})  ->  Nueva contraseña: {nueva}")
    salida("Anótela ahora: no se vuelve a mostrar. Después puede cambiarla con este mismo script (--clave).")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("correo", nargs="?", help=f"correo de la cuenta (por defecto {CORREO_POR_DEFECTO})")
    parser.add_argument("--todas", action="store_true", help="resetear todas las cuentas")
    parser.add_argument("--listar", action="store_true", help="solo listar las cuentas")
    parser.add_argument("--clave", help="contraseña a poner en lugar de una aleatoria")
    args = parser.parse_args()
    from app import create_app

    with create_app().app_context():
        try:
            sys.exit(ejecutar(args.correo, args.todas, args.listar, args.clave))
        except ValueError as error:
            print(error)
            sys.exit(1)


if __name__ == "__main__":
    main()
