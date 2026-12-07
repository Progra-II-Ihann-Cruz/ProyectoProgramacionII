"""Importación del formato provisional descrito en docs/carga_excel.md."""

from datetime import date, datetime
from decimal import Decimal
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from models.liquidacion import Liquidacion
from models.plan_inversion import PlanInversion


TIPOS = {
    "Plan de inversión": (PlanInversion, "/api/planes-inversion"),
    "Liquidación": (Liquidacion, "/api/liquidaciones"),
}


def valor(campo, celda):
    dato = celda.value

    if celda.data_type in ("f", "e"):
        raise ValueError(f"{celda.coordinate}: usá un valor calculado y válido.")

    if isinstance(dato, datetime):
        dato = dato.date()

    if isinstance(dato, date):
        return dato.isoformat()

    if campo.startswith("monto_") or campo in (
        "saldo_sin_usar", "subtotal", "precio_unitario"
    ):
        if isinstance(dato, (float, int)) and not isinstance(dato, bool):
            return format(Decimal(str(dato)), "f")

    return dato


def leer_documento(ruta, tipo):
    try:
        libro = load_workbook(ruta, read_only=True, data_only=False)
    except (BadZipFile, InvalidFileException, OSError, KeyError) as error:
        raise ValueError("No se pudo abrir el archivo como libro XLSX.") from error

    try:
        if not {"Datos", "Detalle"}.issubset(libro.sheetnames):
            raise ValueError("El libro requiere las hojas Datos y Detalle.")

        datos = {}
        for fila in libro["Datos"].rows:
            if all(celda.value is None for celda in fila):
                continue

            campo = fila[0].value
            if not isinstance(campo, str) or len(fila) < 2 or campo in datos:
                raise ValueError("Revisá los nombres y valores en la hoja Datos.")

            datos[campo] = valor(campo, fila[1])

        filas = iter(libro["Detalle"].rows)
        encabezados = [celda.value for celda in next(filas, ())]

        while encabezados and encabezados[-1] is None:
            encabezados.pop()

        if (
            not encabezados
            or not all(isinstance(campo, str) for campo in encabezados)
            or len(set(encabezados)) != len(encabezados)
        ):
            raise ValueError("Revisá los encabezados de la primera fila de Detalle.")

        datos["detalle"] = []
        for fila in filas:
            if any(celda.value is not None for celda in fila):
                datos["detalle"].append({
                    campo: valor(campo, celda)
                    for campo, celda in zip(encabezados, fila)
                })

        modelo, _ = TIPOS[tipo]
        modelo(datos)
        return datos
    finally:
        libro.close()