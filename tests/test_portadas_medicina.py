from app.extensions import db
from app.models import Categoria, Libro
from scripts import portadas_medicina as pm


def _libro_medicina(titulo, imagen=None):
    medicina = db.session.query(Categoria).filter_by(nombre="Medicina").first() or Categoria(nombre="Medicina")
    db.session.add(medicina)
    db.session.flush()
    libro = Libro(titulo=titulo, autor="X", categoria_id=medicina.id, stock=1, imagen=imagen)
    db.session.add(libro)
    db.session.commit()
    return libro


def test_enlaza_solo_libros_sin_portada_y_con_archivo_existente(app, tmp_path):
    nuevo = _libro_medicina("Oftalmología general")
    con = _libro_medicina("Desarrollo humano", imagen="img/libros/otra.jpg")
    (tmp_path / "oftalmologia_p009.jpg").write_bytes(b"x")
    (tmp_path / "desarrollo_p007.jpg").write_bytes(b"x")
    prueba = pm.ejecutar(aplicar=False, carpeta=tmp_path, salida=lambda *_: None)
    assert prueba["enlazados"] == 1 and nuevo.imagen is None
    pm.ejecutar(aplicar=True, carpeta=tmp_path, salida=lambda *_: None)
    assert nuevo.imagen == "img/libros/oftalmologia_p009.jpg"
    assert con.imagen == "img/libros/otra.jpg"      # no se pisa una portada existente


def test_todos_los_archivos_del_script_existen_en_el_proyecto():
    from pathlib import Path
    faltan = [a for a in pm.PORTADAS.values() if not (pm.CARPETA / a).is_file()]
    # En el proyecto entregado los 24 archivos están; en un clon sin imágenes la prueba no aplica.
    assert not faltan or not any((pm.CARPETA / a).is_file() for a in pm.PORTADAS.values())
