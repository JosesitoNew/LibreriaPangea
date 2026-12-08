"""Reportes mensuales por vendedor y por libro, en pantalla, CSV y PDF (RF-12, RF-13)."""
import csv
import io
from calendar import monthrange
from datetime import datetime
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import func, select

from app.extensions import db
from app.models import DetalleVenta, Libro, Usuario, Venta
from app.services import ValidacionError


def rango_mes(anio: int, mes: int):
    if not (2000 <= anio <= 2100) or not (1 <= mes <= 12):
        raise ValidacionError("Seleccione un año entre 2000 y 2100 y un mes válido.")
    ultimo = monthrange(anio, mes)[1]
    return datetime(anio, mes, 1, 0, 0, 0), datetime(anio, mes, ultimo, 23, 59, 59)


def resumen(anio: int, mes: int) -> dict:
    inicio, fin = rango_mes(anio, mes)
    por_vendedor = db.session.execute(
        select(Usuario.nombre, func.count(Venta.id), func.coalesce(func.sum(Venta.total), 0))
        .join(Venta, Venta.usuario_id == Usuario.id)
        .where(Venta.fecha_hora.between(inicio, fin))
        .group_by(Usuario.id, Usuario.nombre)
        .order_by(Usuario.nombre)
    ).all()
    por_libro = db.session.execute(
        select(Libro.titulo, func.sum(DetalleVenta.cantidad), func.sum(DetalleVenta.subtotal))
        .join(DetalleVenta, DetalleVenta.libro_id == Libro.id)
        .join(Venta, Venta.id == DetalleVenta.venta_id)
        .where(Venta.fecha_hora.between(inicio, fin))
        .group_by(Libro.id, Libro.titulo)
        .order_by(Libro.titulo)
    ).all()
    filas_detalle = db.session.execute(
        select(Usuario.id, Usuario.nombre, Libro.titulo,
               func.sum(DetalleVenta.cantidad), func.sum(DetalleVenta.subtotal))
        .join(Venta, Venta.usuario_id == Usuario.id)
        .join(DetalleVenta, DetalleVenta.venta_id == Venta.id)
        .join(Libro, Libro.id == DetalleVenta.libro_id)
        .where(Venta.fecha_hora.between(inicio, fin))
        .group_by(Usuario.id, Usuario.nombre, Libro.id, Libro.titulo)
        .order_by(Usuario.nombre, Libro.titulo)
    ).all()
    detalle = {}
    for usuario_id, nombre, titulo, cantidad, total in filas_detalle:
        vendedor = detalle.setdefault(usuario_id, {"nombre": nombre, "libros": [], "subtotal": Decimal("0.00")})
        total = Decimal(str(total or 0))
        vendedor["libros"].append({"titulo": titulo, "cantidad": int(cantidad or 0), "total": total})
        vendedor["subtotal"] += total
    total_general = sum((Decimal(str(t)) for _, _, t in por_vendedor), Decimal("0.00"))
    return {
        "anio": anio,
        "mes": mes,
        "vendedores": [
            {"nombre": n, "ventas": int(c), "total": Decimal(str(t))} for n, c, t in por_vendedor
        ],
        "libros": [
            {"titulo": t, "cantidad": int(c or 0), "total": Decimal(str(s or 0))} for t, c, s in por_libro
        ],
        "detalle_vendedores": list(detalle.values()),
        "total_general": total_general,
    }


def csv_mensual(anio: int, mes: int) -> str:
    datos = resumen(anio, mes)
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow([f"Reporte mensual Librería Pangea {mes:02d}/{anio}"])
    escritor.writerow([])
    escritor.writerow(["Ventas por vendedor"])
    escritor.writerow(["Vendedor", "Número de ventas", "Total (Bs)"])
    for fila in datos["vendedores"]:
        escritor.writerow([fila["nombre"], fila["ventas"], f"{fila['total']:.2f}"])
    escritor.writerow([])
    escritor.writerow(["Ventas por libro"])
    escritor.writerow(["Libro", "Ejemplares vendidos", "Total (Bs)"])
    for fila in datos["libros"]:
        escritor.writerow([fila["titulo"], fila["cantidad"], f"{fila['total']:.2f}"])
    escritor.writerow([])
    escritor.writerow(["Detalle por vendedor"])
    escritor.writerow(["Vendedor", "Libro", "Cantidad", "Total (Bs)"])
    for vendedor in datos["detalle_vendedores"]:
        for fila in vendedor["libros"]:
            escritor.writerow([vendedor["nombre"], fila["titulo"], fila["cantidad"], f"{fila['total']:.2f}"])
        escritor.writerow([vendedor["nombre"], "Subtotal", "", f"{vendedor['subtotal']:.2f}"])
    escritor.writerow([])
    escritor.writerow(["Total general (Bs)", f"{datos['total_general']:.2f}"])
    return salida.getvalue()


def pdf_mensual(anio: int, mes: int) -> bytes:
    datos = resumen(anio, mes)
    buffer = io.BytesIO()
    estilos = getSampleStyleSheet()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title=f"Reporte {mes:02d}/{anio}")
    elementos = [
        Paragraph(f"Reporte mensual - Librería Pangea, sucursal El Alto ({mes:02d}/{anio})", estilos["Title"]),
        Spacer(1, 12),
        Paragraph("Ventas por vendedor", estilos["Heading2"]),
    ]

    def tabla(encabezados, filas):
        tabla_pdf = Table([encabezados] + filas, repeatRows=1)
        tabla_pdf.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("BACKGROUND", (0, 0), (-1, 0), colors.white),
        ]))
        return tabla_pdf

    elementos.append(tabla(
        ["Vendedor", "Ventas", "Total (Bs)"],
        [[f["nombre"], str(f["ventas"]), f"{f['total']:.2f}"] for f in datos["vendedores"]] or [["Sin ventas", "0", "0.00"]],
    ))
    elementos += [Spacer(1, 16), Paragraph("Ventas por libro", estilos["Heading2"])]
    elementos.append(tabla(
        ["Libro", "Ejemplares", "Total (Bs)"],
        [[f["titulo"], str(f["cantidad"]), f"{f['total']:.2f}"] for f in datos["libros"]] or [["Sin ventas", "0", "0.00"]],
    ))
    elementos += [Spacer(1, 16), Paragraph("Detalle por vendedor", estilos["Heading2"])]
    for vendedor in datos["detalle_vendedores"]:
        elementos.append(Paragraph(vendedor["nombre"], estilos["Heading3"]))
        filas = [[f["titulo"], str(f["cantidad"]), f"{f['total']:.2f}"] for f in vendedor["libros"]]
        filas.append(["Subtotal", "", f"{vendedor['subtotal']:.2f}"])
        elementos += [tabla(["Libro", "Cantidad", "Total (Bs)"], filas), Spacer(1, 8)]
    if not datos["detalle_vendedores"]:
        elementos.append(Paragraph("Sin ventas en este mes.", estilos["Normal"]))
    elementos += [Spacer(1, 16), Paragraph(f"Total general: {datos['total_general']:.2f} Bs.", estilos["Heading3"])]
    doc.build(elementos)
    return buffer.getvalue()
