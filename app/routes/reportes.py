"""Reportes mensuales por vendedor y por libro, con exportación a CSV y PDF (RF-12)."""
from datetime import date
from io import BytesIO

from flask import Blueprint, Response, flash, redirect, render_template, request, send_file, url_for

from app.services import ValidacionError, reportes_service
from app.utils.decorators import rol_requerido

bp = Blueprint("reportes", __name__, url_prefix="/admin/reportes")


def _periodo():
    hoy = date.today()
    try:
        anio = int(request.args.get("anio", hoy.year))
        mes = int(request.args.get("mes", hoy.month))
        reportes_service.rango_mes(anio, mes)
        return anio, mes
    except (TypeError, ValueError, ValidacionError):
        raise ValidacionError("Seleccione un año entre 2000 y 2100 y un mes válido.")


@bp.route("")
@rol_requerido("administrador")
def reporte():
    hoy = date.today()
    datos = None
    try:
        anio, mes = _periodo()
        datos = reportes_service.resumen(anio, mes)
    except ValidacionError as error:
        flash(str(error), "error")
        anio, mes = hoy.year, hoy.month
    return render_template("admin/reportes.html", datos=datos, anio=anio, mes=mes, seccion="reportes")


@bp.route("/csv")
@rol_requerido("administrador")
def reporte_csv():
    try:
        anio, mes = _periodo()
    except ValidacionError as error:
        flash(str(error), "error")
        return redirect(url_for("reportes.reporte"))
    contenido = reportes_service.csv_mensual(anio, mes)
    return Response(
        contenido,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=reporte_{anio}_{mes:02d}.csv"},
    )


@bp.route("/pdf")
@rol_requerido("administrador")
def reporte_pdf():
    try:
        anio, mes = _periodo()
    except ValidacionError as error:
        flash(str(error), "error")
        return redirect(url_for("reportes.reporte"))
    datos = reportes_service.pdf_mensual(anio, mes)
    return send_file(BytesIO(datos), mimetype="application/pdf", as_attachment=True,
                     download_name=f"reporte_{anio}_{mes:02d}.pdf")
