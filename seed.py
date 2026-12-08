"""Carga inicial: categorías, catálogo real de libros (datos/catalogo_completo.txt) y cuentas de demostración.

Uso (después de 'flask --app run db upgrade'):
    python seed.py

Las contraseñas se toman de ADMIN_PASSWORD y VENDEDOR_PASSWORD. Si no existen, se generan
y se muestran UNA sola vez en pantalla. Cámbielas desde la base de datos o cree cuentas propias.
"""
import os
import secrets

from app import create_app
from app.extensions import db
from app.models import Categoria, Usuario

CATEGORIAS = [
    "Matemáticas", "Física", "Química", "Ingeniería civil", "Ingeniería de especialidades",
    "Medicina", "Derecho", "Economía y empresas", "Electrónica y programación",
    "Construcción civil", "Historia y literatura", "Educación infantil", "Carreras varias",
]
CATEGORIAS_DESTACADAS = ["Ingeniería civil", "Medicina", "Derecho"]


def _crear_categorias():
    if db.session.query(Categoria).count():
        return
    for nombre in CATEGORIAS:
        db.session.add(Categoria(nombre=nombre, destacada=nombre in CATEGORIAS_DESTACADAS))
    db.session.commit()
    print(f"Categorías creadas: {len(CATEGORIAS)}")


def _crear_libros():
    """Carga el catálogo real desde datos/catalogo_completo.txt (ver importar_catalogo.py)."""
    import importar_catalogo
    importar_catalogo.importar()
    importar_catalogo.asociar_portadas()   # las portadas de app/static/img/libros/ se emparejan por título


def _crear_cuenta(correo, nombre, rol, activo, variable):
    if db.session.query(Usuario).filter_by(correo=correo).first():
        print(f"La cuenta {correo} ya existe; no se modificó.")
        return
    password = os.environ.get(variable) or secrets.token_urlsafe(10)
    usuario = Usuario(nombre=nombre, correo=correo, rol=rol, activo=activo)
    usuario.set_password(password)
    db.session.add(usuario)
    db.session.commit()
    print(f"Cuenta creada: {correo} (rol {rol}). Contraseña: {password if not os.environ.get(variable) else '(definida en ' + variable + ')'}")


def main():
    app = create_app()
    with app.app_context():
        db.create_all()
        _crear_categorias()
        _crear_libros()
        _crear_cuenta("admin@pangea.bo", "Administrador", "administrador", True, "ADMIN_PASSWORD")
        _crear_cuenta("vendedor@pangea.bo", "Vendedor de demostración", "vendedor", True, "VENDEDOR_PASSWORD")
        print("Carga inicial terminada.")


if __name__ == "__main__":
    main()
