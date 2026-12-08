from app.extensions import db
from app.models import Categoria, Libro
from scripts import portadas_quimica as pq


def _libro_quimica(titulo, autor=None, imagen=None):
    quimica = db.session.query(Categoria).filter_by(nombre="Química").first() or Categoria(nombre="Química")
    db.session.add(quimica)
    db.session.flush()
    libro = Libro(titulo=titulo, autor=autor, categoria_id=quimica.id, stock=1, imagen=imagen)
    db.session.add(libro)
    db.session.commit()
    return libro


def test_enlaza_solo_libros_sin_portada_y_con_archivo_existente(app, tmp_path):
    nuevo = _libro_quimica("Química general", "Leonardo G. Coronel Rodríguez")
    con = _libro_quimica("Química orgánica I", "Susana Ríos R.", imagen="img/libros/otra.jpg")
    (tmp_path / "QUIMICA.jpg").write_bytes(b"x")
    (tmp_path / "QUIMICA_p8.jpg").write_bytes(b"x")
    prueba = pq.ejecutar(aplicar=False, carpeta=tmp_path, salida=lambda *_: None)
    assert prueba["enlazados"] == 1 and nuevo.imagen is None
    pq.ejecutar(aplicar=True, carpeta=tmp_path, salida=lambda *_: None)
    assert nuevo.imagen == "img/libros/QUIMICA.jpg"
    assert con.imagen == "img/libros/otra.jpg"      # no se pisa una portada existente


def test_libro_con_mismo_titulo_y_otro_autor_no_se_confunde(app, tmp_path):
    chang = _libro_quimica("Fisicoquímica", "Raymond Chang")
    castellan = _libro_quimica("Fisicoquímica", "Gilbert W. Castellan")
    (tmp_path / "FISICOQUIMICA_Para_ClENCAS_gui_micas_x_bidle_cas.jpg").write_bytes(b"x")
    pq.ejecutar(aplicar=True, carpeta=tmp_path, salida=lambda *_: None)
    assert chang.imagen == "img/libros/FISICOQUIMICA_Para_ClENCAS_gui_micas_x_bidle_cas.jpg"
    assert castellan.imagen is None


def test_entradas_sin_archivo_en_carpeta_se_informan_y_no_se_enlazan(app, tmp_path):
    libro = _libro_quimica("Química: Curso básico", "Elsa Franco de Molina, Lidia Verduguez Villarroel")
    salida = []
    resumen = pq.ejecutar(aplicar=True, carpeta=tmp_path, salida=salida.append)
    assert resumen["sin_archivo"] == 1 and libro.imagen is None
    assert any("falta el archivo QUIMICA_7_C1_rico.jpg" in linea for linea in salida)


def test_cada_entrada_apunta_a_un_archivo_distinto():
    archivos = [a for _, _, a in pq.PORTADAS]
    assert len(archivos) == len(set(archivos))


def test_todos_los_archivos_del_script_estan_en_el_proyecto():
    faltan = [a for _, _, a in pq.PORTADAS if not (pq.CARPETA / a).is_file()]
    assert not faltan, f"faltan en app/static/img/libros/: {faltan}"
