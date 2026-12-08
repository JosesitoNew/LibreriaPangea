"""Pruebas de reportes mensuales: CB-05 y exportación a CSV y PDF."""
from datetime import datetime
from decimal import Decimal

from app.extensions import db
from app.models import Venta
from app.services import reportes_service, ventas_service
from tests.conftest import login


def test_cb05_mes_sin_ventas_da_totales_en_cero(datos):
    resultado = reportes_service.resumen(2001, 1)
    assert resultado["vendedores"] == [] and resultado["libros"] == []
    assert resultado["total_general"] == Decimal("0.00")


def test_reporte_suma_ventas_del_mes_por_vendedor_y_libro(datos):
    ventas_service.registrar_venta(datos["vendedor"], [{"libro_id": datos["libro"], "cantidad": 2}])
    ventas_service.registrar_venta(datos["vendedor"], [{"libro_id": datos["libro"], "cantidad": 1}])
    ahora = datetime.now()
    resultado = reportes_service.resumen(ahora.year, ahora.month)
    assert resultado["vendedores"][0]["ventas"] == 2
    assert resultado["vendedores"][0]["total"] == Decimal("165.00")
    assert resultado["libros"][0]["cantidad"] == 3
    assert resultado["total_general"] == Decimal("165.00")


def test_csv_incluye_encabezados_y_totales(datos):
    ventas_service.registrar_venta(datos["vendedor"], [{"libro_id": datos["libro"], "cantidad": 1}])
    ahora = datetime.now()
    texto = reportes_service.csv_mensual(ahora.year, ahora.month)
    assert "Ventas por vendedor" in texto and "Ventas por libro" in texto
    assert "Total general (Bs);55.00" in texto or "Total general (Bs),55.00" in texto


def test_pdf_es_un_archivo_pdf_valido(datos):
    ahora = datetime.now()
    contenido = reportes_service.pdf_mensual(ahora.year, ahora.month)
    assert contenido.startswith(b"%PDF")


def test_mes_invalido_se_rechaza(datos):
    import pytest
    from app.services import ValidacionError
    with pytest.raises(ValidacionError):
        reportes_service.rango_mes(2026, 13)


def test_administrador_descarga_reportes_por_http(client, datos):
    login(client, "admin@test.bo", "clave-admin-123")
    ahora = datetime.now()
    csv = client.get(f"/admin/reportes/csv?anio={ahora.year}&mes={ahora.month}")
    assert csv.status_code == 200 and csv.mimetype == "text/csv"
    pdf = client.get(f"/admin/reportes/pdf?anio={ahora.year}&mes={ahora.month}")
    assert pdf.status_code == 200 and pdf.data.startswith(b"%PDF")
    assert client.get("/admin/reportes?anio=2026&mes=99").status_code == 200


# ---------- Etapa 2: detalle por vendedor y aislamiento entre vendedores ----------
from app.models import Libro, Usuario


def _segundo_vendedor():
    otro = Usuario(nombre="Otro Vendedor", correo="otro@test.bo", rol="vendedor", activo=True)
    otro.set_password("clave-otro-123")
    db.session.add(otro)
    db.session.commit()
    return otro


def _ventas_de_dos_vendedores(datos):
    otro = _segundo_vendedor()
    db.session.get(Libro, datos["agotado"]).stock = 10
    db.session.commit()
    ventas_service.registrar_venta(datos["vendedor"], [{"libro_id": datos["libro"], "cantidad": 2}])
    ventas_service.registrar_venta(otro.id, [{"libro_id": datos["libro"], "cantidad": 1},
                                             {"libro_id": datos["agotado"], "cantidad": 1}])
    return otro


def test_detalle_por_vendedor_con_subtotales_y_total(datos):
    _ventas_de_dos_vendedores(datos)
    ahora = datetime.now()
    resultado = reportes_service.resumen(ahora.year, ahora.month)
    por_nombre = {v["nombre"]: v for v in resultado["detalle_vendedores"]}
    assert por_nombre["Vendedor"]["subtotal"] == Decimal("110.00")
    assert por_nombre["Vendedor"]["libros"][0]["cantidad"] == 2
    assert por_nombre["Otro Vendedor"]["subtotal"] == Decimal("175.00")
    assert len(por_nombre["Otro Vendedor"]["libros"]) == 2
    assert resultado["total_general"] == Decimal("285.00")
    assert sum(v["subtotal"] for v in resultado["detalle_vendedores"]) == resultado["total_general"]


def test_pantalla_csv_y_pdf_incluyen_el_detalle_por_vendedor(client, datos):
    _ventas_de_dos_vendedores(datos)
    ahora = datetime.now()
    login(client, "admin@test.bo", "clave-admin-123")
    parametros = f"?anio={ahora.year}&mes={ahora.month}"
    pantalla = client.get("/admin/reportes" + parametros).get_data(as_text=True)
    assert "Detalle por vendedor" in pantalla and "Otro Vendedor" in pantalla and "175.00" in pantalla
    assert "Ventas por vendedor" in pantalla and "Ventas por libro" in pantalla  # el reporte actual se conserva
    csv_texto = client.get("/admin/reportes/csv" + parametros).get_data(as_text=True)
    assert "Detalle por vendedor" in csv_texto and "Subtotal" in csv_texto
    pdf = client.get("/admin/reportes/pdf" + parametros)
    assert pdf.status_code == 200 and pdf.data.startswith(b"%PDF")


def test_vendedor_no_ve_reportes_ni_ventas_de_otros(client, datos):
    _ventas_de_dos_vendedores(datos)
    ahora = datetime.now()
    login(client, "vendedor@test.bo", "clave-vend-123")
    for ruta in ("/admin/reportes", "/admin/reportes/csv", "/admin/reportes/pdf", "/admin/ventas"):
        respuesta = client.get(f"{ruta}?anio={ahora.year}&mes={ahora.month}")
        assert respuesta.status_code == 403, ruta
        assert b"Otro Vendedor" not in respuesta.data and b"175.00" not in respuesta.data
    panel = client.get("/panel/vendedor").get_data(as_text=True)
    assert "Otro Vendedor" not in panel and "175.00" not in panel
