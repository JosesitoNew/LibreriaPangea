"""Importa el catálogo real (datos/catalogo_completo.txt) a la base de datos.

Uso:
    python importar_catalogo.py                 # carga si todavía no hay libros
    python importar_catalogo.py --reemplazar    # borra los libros anteriores y vuelve a cargar
    python importar_catalogo.py --stock 2       # el mismo stock para todos (por defecto: el del .txt)

El .txt tiene tres formatos mezclados y el lector entiende los tres:
  1. bloques  TITULO / AUTOR / CATEGORIA / PRECIO / STOCK / CONTENIDO (líneas «- tema»), separados por «---»;
  2. párrafos corridos «TITULO: ... AUTOR: ... CATEGORIA: ... PRECIO: ... STOCK: ... CONTENIDO: - a - b —»;
  3. bloques CATEGORIA / PAGINA / TITULO / AUTOR / CONTENIDO / PRECIO (sin STOCK).
Categoría: la del campo CATEGORIA; si falta, la última CATEGORIA escrita antes de un título (formato 3) o
la del encabezado «CATALOGO ...» más cercano.
Stock: el del .txt; si no trae, 1, 2 o 3 según la fama (listas STOCK_3 y STOCK_2). «AGOTADO» = stock 0.
Cada ejecución escribe datos/informe_importacion.csv con las observaciones (precio dudoso, omitidos).
"""
import argparse
import csv
import re
import sys
from decimal import Decimal
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RUTA_TXT = BASE_DIR / "datos" / "catalogo_completo.txt"
RUTA_INFORME = BASE_DIR / "datos" / "informe_importacion.csv"

# Nombre normalizado (sin tildes, mayúsculas, sin «.pdf», «INGE», «CATALOGO») -> categoría del sistema.
CATEGORIAS_TXT = {
    "CARRERAS VARIAS": "Carreras varias",
    "DERECHO": "Derecho",
    "CONSTRUCCION CIVIL": "Construcción civil",
    "CONTRUCCION CIVIL": "Construcción civil",
    "ECONOMIA Y EMPRESAS": "Economía y empresas",
    "EDUCACION INFANTIL": "Educación infantil",
    "ELECTRONICA Y PROGRAMACION": "Electrónica y programación",
    "HISTORIA Y LITERATURA": "Historia y literatura",
    "INGENIERIA CIVIL": "Ingeniería civil",
    "INGENIERIA ESPECIALIDADES": "Ingeniería de especialidades",
    "INGENIERIA ESPECIALIZADAS": "Ingeniería de especialidades",
    "FISICA": "Física",
    "MATEMATICA": "Matemáticas",
    "MATEMATICAS": "Matemáticas",
    "QUIMICA": "Química",
    "MEDICINA": "Medicina",
}
PRECIO_MIN_CONFIABLE = Decimal("10")    # el OCR suele cortar «55» en «5»
PRECIO_MAX_CONFIABLE = Decimal("500")

# Fama = demanda esperada. Palabras (sin tildes, en minúsculas) que aparecen en el título.
STOCK_3 = ("ley ", "leyes", "codigo", "constitucion", "baldor", "aritmetica", "algebra", "geometria",
           "trigonometria", "calculo", "schaum", "anatomia", "banco de preguntas", "razonamiento")
STOCK_2 = ("fisica", "quimica", "contabilidad", "estadistica", "ecuaciones", "mecanica", "termodinamica",
           "hidraulica", "resistencia", "diccionario", "matematica", "economia", "derecho", "programacion",
           "historia", "biologia", "fisiologia", "farmacologia", "topografia", "estructuras", "hormigon")

PALABRAS_DE_LIBRO = {"TOMO", "VOL", "PARTE", "LIBRO"}
SIGLAS_LARGAS = {"PYMES", "NIIF"}
CONECTORES = {"DE", "LA", "EL", "LOS", "LAS", "Y", "EN", "DEL", "PARA", "CON", "UN", "UNA", "AL", "POR", "O", "E"}
TITULO_GENERICO = re.compile(r"^(tomo|volumen|vol\.?|nacional|cuaderno)(\s+[\divxlc]+)?$", re.IGNORECASE)


def _sin_tildes(texto: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c)).lower()


def stock_por_fama(titulo: str, categoria: str) -> int:
    base = _sin_tildes(titulo) + " "
    if any(p in base for p in STOCK_3):
        return 3
    if any(p in base for p in STOCK_2):
        return 2
    return 1


def limpiar_titulo(texto: str) -> str:
    """Quita símbolos sueltos de los bordes y espacios repetidos; no corrige palabras."""
    texto = re.sub(r"\s+", " ", texto).strip()
    texto = re.sub(r"^[^\w¿¡(«“\"]+", "", texto)
    texto = re.sub(r"[^\w.?!)»”\"]+$", "", texto)
    texto = re.sub(r"\s+\.+$", "", texto)  # un punto suelto separado por espacio es un símbolo perdido
    return texto[:200].strip()


def formatear_titulo(titulo: str) -> str:
    """'ÁLGEBRA LINEAL' -> 'Álgebra lineal'. Si ya trae minúsculas, se deja como está."""
    letras = [c for c in titulo if c.isalpha()]
    if not letras:
        return titulo
    if sum(c.isupper() for c in letras) / len(letras) < 0.8:
        # Título mixto («RAZONAMIENTO Matemático ... TOMO 1»): solo se bajan las palabras largas en MAYÚSCULAS;
        # las siglas cortas (DECO, UMSA, PSA) se respetan.
        palabras = []
        for p in titulo.split(" "):
            solo = re.sub(r"\W", "", p)
            larga = solo.isupper() and solo not in SIGLAS_LARGAS and (len(solo) >= 5 or solo in PALABRAS_DE_LIBRO or solo in CONECTORES) and not re.search(r"[\d.]", p)
            palabras.append(p.lower() if larga else p)
        texto = " ".join(palabras)
        return texto[:1].upper() + texto[1:] if texto != titulo else titulo
    palabras = []
    for p in titulo.split(" "):
        solo = re.sub(r"\W", "", p)
        sigla = (bool(re.fullmatch(r"[IVXLC]+", solo)) or (0 < len(solo) <= 4 and not re.search(r"[AEIOUÁÉÍÓÚ]", solo))
                 or bool(re.search(r"\d", p)) or bool(re.search(r"[A-Za-z]\.[A-Za-z]", p)))   # II, C++, I-2014, E.I.S.
        palabras.append(p if sigla else p.lower())
    texto = " ".join(palabras)
    return texto[:1].upper() + texto[1:]


def leer_precio(texto: str):
    """'55 Bs.' -> Decimal('55.00'); 'AGOTADO' o vacío -> None."""
    m = re.search(r"(\d+(?:[.,]\d+)?)", texto or "")
    return Decimal(m.group(1).replace(",", ".")).quantize(Decimal("0.01")) if m else None


def clave_categoria(texto: str) -> str:
    t = _sin_tildes(texto).upper().replace("_", " ")
    t = re.sub(r"\.PDF\b|:", " ", t)
    t = re.sub(r"^\s*(CATALOGO DE LIBROS\s*-|CATALOGO|INGE)\s+", "", t.strip())
    return re.sub(r"\s+", " ", t).strip()


_CAMPOS = ("TITULO", "AUTOR", "CATEGORIA", "PRECIO", "STOCK", "PAGINA", "CONTENIDO")
_ETIQUETA = re.compile(r"^(%s):\s*(.*)$" % "|".join(_CAMPOS))
_EN_LINEA = re.compile(r"\b(TITULO|AUTOR|CATEGORIA|PRECIO|STOCK|CONTENIDO):\s*")
_ENCABEZADO = re.compile(r"^\s*(cat[aá]logo\b.*|[A-ZÁÉÍÓÚ ]{5,}:)\s*$", re.IGNORECASE)


def leer_catalogo(ruta: Path = RUTA_TXT) -> list[dict]:
    """Devuelve dicts con: seccion, TITULO, AUTOR, CATEGORIA, PRECIO, STOCK, PAGINA y contenido (lista)."""
    lineas = ruta.read_text(encoding="utf-8").replace("\r", "").split("\n")
    registros, seccion, vigente, actual, i = [], None, "", None, 0

    def nuevo():
        return {"seccion": seccion, "vigente": vigente, "TITULO": None, "AUTOR": "", "CATEGORIA": "", "PRECIO": "",
                "STOCK": "", "PAGINA": "", "contenido": []}

    while i < len(lineas):
        linea = lineas[i].strip()
        i += 1
        if not linea:
            continue
        if linea == "---":
            actual = None
        elif (_ENCABEZADO.match(linea) and not linea.startswith("- ")
              and linea.rstrip(":").strip().upper() not in _CAMPOS):
            seccion, vigente, actual = linea, "", None
        elif linea.startswith("TITULO:"):
            siguiente = lineas[i].strip() if i < len(lineas) else ""
            if " AUTOR:" in linea or (not _ETIQUETA.match(siguiente) and " AUTOR:" in siguiente):
                # formato 2: todo el libro en un párrafo corrido, cortado en varias líneas
                bloque = [linea]
                while i < len(lineas) and lineas[i].strip() and not lineas[i].strip().startswith("TITULO:"):
                    bloque.append(lineas[i].strip())
                    i += 1
                partes = _EN_LINEA.split(" ".join(bloque).rstrip("—").strip())
                registro = nuevo()
                for k in range(1, len(partes), 2):
                    campo, valor = partes[k], partes[k + 1].strip()
                    if campo == "CONTENIDO":
                        registro["contenido"] = [x.strip() for x in re.split(r"(?:^|\s)-\s+", valor) if x.strip()]
                    else:
                        registro[campo] = valor
                registros.append(registro)
                actual = None
                continue
            if actual is None or actual["TITULO"] is not None:
                actual = nuevo()
                registros.append(actual)
            actual["TITULO"] = linea[7:].strip()
        elif _ETIQUETA.match(linea):
            campo, valor = _ETIQUETA.match(linea).groups()
            if campo in ("CATEGORIA", "PAGINA"):    # en el formato 3 van ANTES del título
                if actual is None or actual[campo] or actual["PRECIO"] or actual["contenido"]:
                    actual = nuevo()
                    registros.append(actual)
                actual[campo] = valor.strip()
                if campo == "CATEGORIA":      # una CATEGORIA antes del título vale para los libros que siguen
                    vigente = actual["vigente"] = valor.strip()
            elif actual is not None and campo != "CONTENIDO":
                actual[campo] = valor.strip()
        elif linea.startswith("- ") and actual is not None:
            actual["contenido"].append(linea[2:].strip())
    return [r for r in registros if r["TITULO"]]


def _categoria(registro: dict) -> str:
    for texto in (registro["CATEGORIA"], registro.get("vigente", ""), registro["seccion"] or ""):
        if texto.strip() and clave_categoria(texto) in CATEGORIAS_TXT:
            return CATEGORIAS_TXT[clave_categoria(texto)]
    raise ValueError(f"Libro sin categoría reconocible: {registro['TITULO']!r} ({registro['CATEGORIA']!r} / {registro['seccion']!r})")


def preparar(libros: list[dict]) -> tuple[list[dict], list[dict]]:
    """Limpia, descarta duplicados exactos y títulos inútiles. Devuelve (para_importar, informe)."""
    vistos, resultado, informe = set(), [], []
    for item in libros:
        categoria = _categoria(item)
        original = item["TITULO"]
        titulo = formatear_titulo(limpiar_titulo(original))
        autor = re.sub(r"\s+", " ", item["AUTOR"]).strip()[:150] or None
        contenido = "\n".join(re.sub(r"(?<!\.)\.$", "", formatear_titulo(x)) for x in item["contenido"]).strip()[:5000] or None
        agotado = "AGOTADO" in item["PRECIO"].upper()
        precio = None if agotado else leer_precio(item["PRECIO"])
        detectado = precio
        notas = []
        if agotado:
            notas.append("agotado: stock 0")
        if precio is not None and not (PRECIO_MIN_CONFIABLE <= precio <= PRECIO_MAX_CONFIABLE):
            notas.append(f"precio dudoso ({precio} Bs): no se importó, quedó como «Consultar precio»")
            precio = None
        if item["STOCK"].strip().isdigit():
            stock = int(item["STOCK"])
        else:
            stock = 0 if agotado else stock_por_fama(titulo, categoria)
        if agotado:
            stock = 0
        if "ilegible" in original.lower() or not re.search(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]{3}", titulo) or TITULO_GENERICO.match(titulo):
            informe.append({**_fila(categoria, original, item, detectado, precio, stock),
                            "observacion": "título ilegible o genérico: NO importado"})
            continue
        clave = (categoria, titulo.lower(), contenido)
        if clave in vistos:
            informe.append({**_fila(categoria, titulo, item, detectado, precio, stock), "observacion": "duplicado exacto: omitido"})
            continue
        vistos.add(clave)
        resultado.append({"categoria": categoria, "titulo": titulo, "autor": autor, "contenido": contenido,
                          "precio": precio, "stock": stock})
        informe.append({**_fila(categoria, titulo, item, detectado, precio, stock), "observacion": "; ".join(notas)})
    return resultado, informe


def _fila(categoria, titulo, item, detectado, importado, stock):
    return {"categoria": categoria, "titulo": titulo, "pagina_pdf": item["PAGINA"],
            "precio_detectado": detectado if detectado is not None else "",
            "precio_importado": importado if importado is not None else "", "stock": stock}


def escribir_informe(informe: list[dict], ruta: Path = RUTA_INFORME) -> None:
    campos = ["categoria", "titulo", "pagina_pdf", "precio_detectado", "precio_importado", "stock", "observacion"]
    with ruta.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: Excel lo abre bien
        escritor = csv.DictWriter(f, fieldnames=campos)
        escritor.writeheader()
        escritor.writerows(informe)


def importar(reemplazar: bool = False, stock: int | None = None, ruta: Path = RUTA_TXT) -> int:
    """Carga el catálogo en la base. Debe llamarse dentro de un app_context. Devuelve libros creados.

    stock=None usa el stock por fama (1, 2 o 3); un número lo aplica igual a todos los libros.
    """
    from app.extensions import db
    from app.models import Categoria, DetalleVenta, Libro, MovimientoInventario

    if db.session.query(Libro).count():
        if not reemplazar:
            print("Ya hay libros cargados; no se importó nada (use --reemplazar para volver a cargar).")
            return 0
        usados = {i for (i,) in db.session.query(DetalleVenta.libro_id).distinct()} | \
                 {i for (i,) in db.session.query(MovimientoInventario.libro_id).distinct()}
        for libro in db.session.query(Libro).all():
            if libro.id in usados:        # con historial: no se borra, solo se oculta
                libro.activo, libro.destacado = False, False
            else:
                db.session.delete(libro)
        db.session.commit()

    para_importar, informe = preparar(leer_catalogo(ruta))
    categorias = {c.nombre: c for c in db.session.query(Categoria).all()}
    for datos in para_importar:
        if datos["categoria"] not in categorias:
            categorias[datos["categoria"]] = Categoria(nombre=datos["categoria"], destacada=False)
            db.session.add(categorias[datos["categoria"]])
    db.session.flush()
    for datos in para_importar:
        db.session.add(Libro(
            titulo=datos["titulo"], autor=datos["autor"], contenido=datos["contenido"],
            precio_venta=datos["precio"], stock=datos["stock"] if stock is None else stock,
            destacado=False, activo=True, categoria_id=categorias[datos["categoria"]].id,
        ))
    db.session.commit()
    escribir_informe(informe)
    print(f"Libros importados: {len(para_importar)} (omitidos: {len(informe) - len(para_importar)}; ver el informe).")
    print(f"Informe de revisión: {RUTA_INFORME}")
    return len(para_importar)


def asociar_portadas() -> int:
    """Empareja las imágenes de app/static/img/libros/ con los títulos y guarda libro.imagen (app_context activo)."""
    from scripts import asociar_portadas as ap
    resumen = ap.ejecutar(aplicar=True, salida=lambda *_: None)
    print(f"Portadas asociadas: {resumen['coincidencias']} (libros sin portada: {resumen['sin_portada']}).")
    return resumen["coincidencias"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reemplazar", action="store_true", help="borra los libros actuales antes de importar")
    parser.add_argument("--stock", type=int, default=None, help="mismo stock para todos (defecto: el del .txt)")
    args = parser.parse_args(argv)
    from app import create_app
    from app.extensions import db
    app = create_app()
    with app.app_context():
        db.create_all()
        importar(reemplazar=args.reemplazar, stock=args.stock)
        asociar_portadas()


if __name__ == "__main__":
    sys.exit(main())
