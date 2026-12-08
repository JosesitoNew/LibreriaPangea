"""Permisos por rol: el administrador y el cajero añaden y editan; el usuario solo visualiza."""
from app.extensions import db
from app.models import Categoria, Libro, Usuario
from tests.conftest import login


def _crear_usuario(correo="lector@test.bo", clave="clave-lector-1"):
    cuenta = Usuario(nombre="Lector", correo=correo, rol="usuario", activo=True)
    cuenta.set_password(clave)
    db.session.add(cuenta)
    db.session.commit()
    return cuenta


def _form_libro(categoria_id, titulo="Libro del cajero"):
    return {"titulo": titulo, "precio_venta": "30", "stock": "0", "categoria_id": str(categoria_id)}


def test_usuario_ve_el_catalogo_pero_no_las_secciones_de_edicion(client, datos):
    _crear_usuario()
    respuesta = login(client, "lector@test.bo", "clave-lector-1")
    assert respuesta.status_code == 302 and respuesta.location.endswith("/")
    assert client.get("/").status_code == 200
    assert client.get(f"/libro/{datos['libro']}").status_code == 200
    for ruta in ("/admin/libros", "/admin/libros/nuevo", f"/admin/libros/{datos['libro']}/editar",
                 "/admin/categorias", f"/admin/categorias/{datos['categoria']}/editar",
                 "/admin/cuentas", "/panel/vendedor"):
        assert client.get(ruta).status_code == 403, ruta


def test_usuario_no_puede_crear_ni_editar_por_post(client, datos):
    _crear_usuario()
    login(client, "lector@test.bo", "clave-lector-1")
    assert client.post("/admin/libros/nuevo", data=_form_libro(datos["categoria"])).status_code == 403
    assert client.post("/admin/categorias/nueva", data={"nombre": "Nueva"}).status_code == 403
    assert client.post(f"/admin/libros/{datos['libro']}/editar", data=_form_libro(datos["categoria"])).status_code == 403
    assert db.session.query(Libro).filter_by(titulo="Libro del cajero").count() == 0


def test_visitante_sin_sesion_es_enviado_a_iniciar_sesion(client, datos):
    assert client.get("/admin/libros").status_code == 302
    assert client.post("/admin/libros/nuevo", data=_form_libro(datos["categoria"])).status_code == 302


def test_cajero_anade_y_edita_libros(client, datos):
    login(client, "vendedor@test.bo", "clave-vend-123")
    client.post("/admin/libros/nuevo", data=_form_libro(datos["categoria"]), follow_redirects=True)
    libro = db.session.query(Libro).filter_by(titulo="Libro del cajero").one()
    assert str(libro.precio_venta) == "30.00"
    client.post(f"/admin/libros/{libro.id}/editar", data={**_form_libro(datos["categoria"], "Editado"), "precio_venta": "40"})
    assert db.session.get(Libro, libro.id).titulo == "Editado"
    assert str(db.session.get(Libro, libro.id).precio_venta) == "40.00"


def test_cajero_anade_y_edita_categorias(client, datos):
    login(client, "vendedor@test.bo", "clave-vend-123")
    client.post("/admin/categorias/nueva", data={"nombre": "Arquitectura"}, follow_redirects=True)
    categoria = db.session.query(Categoria).filter_by(nombre="Arquitectura").one()
    client.post(f"/admin/categorias/{categoria.id}/editar", data={"nombre": "Arquitectura y diseño"})
    assert db.session.get(Categoria, categoria.id).nombre == "Arquitectura y diseño"


def test_no_se_repite_el_nombre_de_una_categoria_al_editar(client, datos):
    login(client, "admin@test.bo", "clave-admin-123")
    respuesta = client.post(f"/admin/categorias/{datos['otra']}/editar",
                            data={"nombre": "Electrónica y programación"}, follow_redirects=True)
    assert "Ya existe una categoría" in respuesta.get_data(as_text=True)


def test_administrador_asciende_usuario_a_cajero(client, datos):
    cuenta = _crear_usuario()
    login(client, "admin@test.bo", "clave-admin-123")
    client.post(f"/admin/cuentas/{cuenta.id}/rol", data={"rol": "vendedor"})
    assert db.session.get(Usuario, cuenta.id).rol == "vendedor"
    client.post(f"/admin/cuentas/{cuenta.id}/rol", data={"rol": "administrador"})   # no se puede crear administradores
    assert db.session.get(Usuario, cuenta.id).rol == "vendedor"


def test_cajero_no_puede_cambiar_roles(client, datos):
    cuenta = _crear_usuario()
    login(client, "vendedor@test.bo", "clave-vend-123")
    assert client.post(f"/admin/cuentas/{cuenta.id}/rol", data={"rol": "vendedor"}).status_code == 403
    assert db.session.get(Usuario, cuenta.id).rol == "usuario"


def test_el_menu_de_edicion_solo_aparece_para_quien_puede(client, datos):
    login(client, "vendedor@test.bo", "clave-vend-123")
    texto = client.get("/admin/libros").get_data(as_text=True)
    assert "Nuevo libro" in texto and ">Cuentas<" not in texto and ">Reportes<" not in texto
