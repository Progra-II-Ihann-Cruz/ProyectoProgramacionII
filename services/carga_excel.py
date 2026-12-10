"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: carga_excel.py
Goals........: Read and validate investment plans and liquidations from Excel
Professor....: Jorge Ruiz (york)
Student......: Federick Umaña Gutiérrez; Ihann Cruz Rosales
================================================================================================

Importación de planes y liquidaciones en formato municipal o de plantilla.
"""
import re
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal, localcontext
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from models.plan_inversion import PlanInversion
from models.liquidacion import Liquidacion


TIPOS = {
    "Plan de inversión": (PlanInversion, "/api/planes-inversion"),
    "Liquidación": (Liquidacion, "/api/liquidaciones"),
}

TITULOS_MUNICIPALES = {
    "Plan de inversión": "solicitud de fondos para proyectos de inversión",
    "Liquidación": "informe de liquidación de fondos municipales otorgados",
}

TIPOS_BENEFICIARIO_MUNICIPAL = {"jun": "junta", "ins": "institucion"}


def etiqueta(celda):
    return " ".join(str(celda.value or "").split()).casefold()


@contextmanager
def abrir_libro(ruta, *, data_only=False):
    try:
        libro = load_workbook(ruta, read_only=True, data_only=data_only)
        try:
            yield libro
        finally:
            libro.close()
    except (BadZipFile, InvalidFileException, OSError, KeyError, ParseError) as error:
        raise ValueError("No se pudo leer el archivo como libro XLSX.") from error


def hoja_municipal(libro, tipo):
    for hoja in libro.worksheets:
        if etiqueta(hoja["A2"]) == TITULOS_MUNICIPALES[tipo]:
            return hoja
    raise ValueError(f"El libro no tiene el formato municipal de {tipo.lower()} ni la plantilla Datos y Detalle.")


def tipo_beneficiario_municipal(codigo):
    prefijo = codigo.partition("-")[0].casefold()
    tipo = TIPOS_BENEFICIARIO_MUNICIPAL.get(prefijo)
    if tipo is None:
        raise ValueError(f"El código municipal {codigo} debe comenzar con Jun- o Ins-.")
    return tipo


def leer_referencia_municipal(ruta, tipo):
    with abrir_libro(ruta) as libro:
        if {"Datos", "Detalle"}.issubset(libro.sheetnames):
            return None
        hoja = hoja_municipal(libro, tipo)
        codigo = texto_municipal(hoja["B5"], identificador=True)
        return f"{texto_municipal(hoja['B6'])} ({codigo})", tipo_beneficiario_municipal(codigo)


def texto_municipal(celda, *, identificador=False):
    dato = celda.value
    if identificador and type(dato) is int:
        return str(dato)
    if celda.data_type not in ("f", "e") and isinstance(dato, str) and dato.strip():
        return dato.strip()
    ubicacion = getattr(celda, "coordinate", "Celda vacía")
    raise ValueError(f"{ubicacion}: falta un texto o identificador válido.")


def numero_municipal(celda, cache):
    ubicacion = getattr(celda, "coordinate", "Celda vacía")
    if celda.data_type == "f":
        celda = cache[ubicacion]
    dato = celda.value
    if type(dato) in (int, float) and re.fullmatch(r"-?[0-9]{1,32}(?:\.[0-9]{1,2})?", str(dato)):
        return Decimal(str(dato))
    raise ValueError(f"{ubicacion}: se requiere un número válido con hasta dos decimales.")


def cotejar(celda, cache, calculado):
    # Los derivados de este formato se reconstruyen cuando Excel no dejó caché.
    if celda.data_type == "f" and cache[celda.coordinate].value is None:
        return
    if numero_municipal(celda, cache) != calculado:
        raise ValueError(f"{celda.coordinate}: el importe no coincide con el detalle.")


def extraer_municipal(hoja, cache, tipo, metadatos):
    plan = tipo == "Plan de inversión"
    cabecera = 14 if plan else 16
    campos = ("Proveedor", "Proforma", "Cantidad", "Pre Unitario") if plan else (
        "Proveedor", "Factura", "Requerido", "Asignado"
    )
    if (etiqueta(hoja[f"A{cabecera}"]) != "detalle"
            or any(etiqueta(hoja[f"{col}{cabecera}"]) != campo.casefold()
                   for col, campo in zip("GHIJ", campos))):
        raise ValueError("No se reconocen los encabezados del detalle municipal.")

    detalle = []
    total = Decimal(0)
    for fila in hoja.iter_rows(min_row=cabecera + 1, max_col=11):
        descripcion, proveedor, referencia, primero, segundo, derivado = (
            fila[i] for i in (0, 6, 7, 8, 9, 10)
        )
        if (plan and etiqueta(primero) == "total inversión") or (
            not plan and etiqueta(referencia) == "totales"
        ):
            cotejar(derivado if plan else segundo, cache, total)
            fila_total = (derivado if plan else segundo).row
            break
        if all(celda.value is None for celda in fila):
            continue
        a = numero_municipal(primero, cache)
        b = numero_municipal(segundo, cache)
        linea = {"descripcion": texto_municipal(descripcion), "proveedor": texto_municipal(proveedor)}
        identificador = texto_municipal(referencia, identificador=True)
        if plan:
            if a != int(a) or not 0 < a < 2**63:
                raise ValueError(f"{primero.coordinate}: se requiere una cantidad entera positiva válida.")
            subtotal = a * b
            cotejar(derivado, cache, subtotal)
            total += subtotal
            linea.update(proforma=identificador, cantidad=int(a),
                         precio_unitario=format(b, "f"), subtotal=format(subtotal, "f"))
        else:
            faltante = a - b
            cotejar(derivado, cache, faltante)
            total += b
            linea.update(factura=identificador, monto_requerido=format(a, "f"),
                         monto_asignado=format(b, "f"), monto_faltante=format(faltante, "f"))
        detalle.append(linea)
    else:
        raise ValueError("No se encontró la fila de totales del documento municipal.")

    datos = {
        **metadatos,
        "tipo_beneficiario": tipo_beneficiario_municipal(texto_municipal(hoja["B5"], identificador=True)),
        "periodo": texto_municipal(hoja["B8"]),
        "descripcion": texto_municipal(hoja["C10" if plan else "C11"]),
        "detalle": detalle,
    }
    if plan:
        datos["monto_solicitado"] = format(total, "f")
    else:
        otorgado = numero_municipal(hoja["B9"], cache)
        saldo = otorgado - total
        if etiqueta(hoja[f"I{fila_total + 1}"]) != "sobrante":
            raise ValueError("No se encontró la fila de sobrante de la liquidación.")
        cotejar(hoja[f"J{fila_total + 1}"], cache, saldo)
        datos.update(monto_otorgado=format(otorgado, "f"), monto_aplicado=format(total, "f"),
                     saldo_sin_usar=format(saldo, "f"))
    return datos


def valor(campo, celda):
    dato = celda.value
    if celda.data_type in ("f", "e"):
        raise ValueError(f"{celda.coordinate}: usá un valor calculado y válido.")
    if isinstance(dato, datetime):
        dato = dato.date()
    if isinstance(dato, date):
        return dato.isoformat()
    if campo.startswith("monto_") or campo in ("saldo_sin_usar", "subtotal", "precio_unitario"):
        if isinstance(dato, (float, int)) and not isinstance(dato, bool):
            return format(Decimal(str(dato)), "f")
    return dato


def leer_documento(ruta, tipo, *, metadatos=None):
    modelo, _ = TIPOS[tipo]
    with abrir_libro(ruta) as libro:
        if not {"Datos", "Detalle"}.issubset(libro.sheetnames):
            hoja = hoja_municipal(libro, tipo)
            if metadatos is None:
                raise ValueError("Indicá el beneficiario, el año presupuestario y la fecha de entrega.")
            with abrir_libro(ruta, data_only=True) as cache, localcontext(prec=64):
                datos = extraer_municipal(hoja, cache[hoja.title], tipo, metadatos)
            modelo(datos)
            return datos
        datos = {}
        for fila in libro["Datos"].rows:
            if all(c.value is None for c in fila):
                continue
            campo = fila[0].value
            if not isinstance(campo, str) or len(fila) < 2 or campo in datos:
                raise ValueError("Revisá los nombres y valores en la hoja Datos.")
            datos[campo] = valor(campo, fila[1])
        filas = iter(libro["Detalle"].rows)
        encabezados = [c.value for c in next(filas, ())]
        while encabezados and encabezados[-1] is None:
            encabezados.pop()
        if not encabezados or not all(isinstance(c, str) for c in encabezados) or len(set(encabezados)) != len(encabezados):
            raise ValueError("Revisá los encabezados de la primera fila de Detalle.")
        datos["detalle"] = []
        for fila in filas:
            if any(c.value is not None for c in fila):
                datos["detalle"].append({c: valor(c, celda) for c, celda in zip(encabezados, fila)})
        modelo(datos)
        return datos
