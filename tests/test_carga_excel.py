"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: test_carga_excel.py
Goals........: Test Excel import, calculations and input validation
Professor....: Jorge Ruiz (york)
Student......: Federick Umaña Gutiérrez
================================================================================================"""

from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from openpyxl import Workbook

from services.carga_excel import leer_documento


PLAN = "Plan de inversión"
LIQUIDACION = "Liquidación"
METADATOS = {"codigo_beneficiario": "3-000-010001", "anio": 2023, "fecha_entrega": "2024-01-15"}


def libro_municipal(tipo):
    libro = Workbook()
    hoja = libro.active
    plan = tipo == PLAN
    hoja["A2"] = (
        "Solicitud de Fondos para proyectos de Inversión" if plan
        else "Informe de liquidación de fondos municipales otorgados"
    )
    hoja["A5"], hoja["B5"] = "Código Asignado", "Ins-001"
    hoja["A6"], hoja["B6"] = "Institución", "Casa de la Cultura"
    hoja["A8"], hoja["B8"] = "Periodo", "2022 - 2023"
    hoja["A10" if plan else "A11"] = (
        "Descripción del proyecto" if plan else "Descripción de la inversión de fondos"
    )
    hoja["C10" if plan else "C11"] = "Equipo y mejoras eléctricas"
    cabecera = 14 if plan else 16
    hoja.cell(cabecera, 1, "Detalle")
    for columna, nombre in enumerate(
        ("Proveedor", "Proforma", "Cantidad", "Pre Unitario", "Sutotal") if plan
        else ("Proveedor", "Factura", "Requerido", "Asignado", "Faltante"), 7
    ):
        hoja.cell(cabecera, columna, nombre)
    if plan:
        partidas = [(1, 2600000), (3, 56723), (30, 8200), (1, 180000)]
        hoja["I19"], hoja["K19"] = "Total Inversión", "=SUM(K15:K18)"
    else:
        partidas = [(2600000, 1252500), (246000, 246000), (180000, 180000)]
        hoja["A9"], hoja["B9"] = "Monto asignado", 1678500
        hoja["H20"], hoja["J20"] = "Totales", "=SUM(J17:J19)"
        hoja["I21"], hoja["J21"] = "Sobrante", "=B9-J20"
    for fila, (primero, segundo) in enumerate(partidas, cabecera + 1):
        hoja.cell(fila, 1, f"Partida {fila}")
        for columna, valor in enumerate(
            ("Proveedor de prueba", 2321099, primero, segundo,
             f"=I{fila}*J{fila}" if plan else f"=I{fila}-J{fila}"), 7
        ):
            hoja.cell(fila, columna, valor)
    return libro


class CargaExcelTest(TestCase):
    def guardar(self, libro):
        carpeta = TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        ruta = Path(carpeta.name) / "documento.xlsx"
        libro.save(ruta)
        return ruta

    def test_plan_recalcula_formulas_sin_cache(self):
        datos = leer_documento(self.guardar(libro_municipal(PLAN)), PLAN, metadatos=METADATOS)
        self.assertEqual(len(datos["detalle"]), 4)
        self.assertEqual(Decimal(datos["monto_solicitado"]), Decimal("3196169"))
        self.assertEqual(datos["detalle"][0]["proforma"], "2321099")
        self.assertEqual(datos["periodo"], "2022 - 2023")
        self.assertEqual(datos["codigo_beneficiario"], METADATOS["codigo_beneficiario"])
        self.assertEqual(datos["anio"], 2023)
        self.assertEqual(datos["fecha_entrega"], "2024-01-15")

    def test_liquidacion_recalcula_faltante_y_saldo(self):
        ruta = self.guardar(libro_municipal(LIQUIDACION))
        datos = leer_documento(ruta, LIQUIDACION, metadatos=METADATOS)
        self.assertEqual(len(datos["detalle"]), 3)
        self.assertEqual(Decimal(datos["monto_aplicado"]), Decimal("1678500"))
        self.assertEqual(Decimal(datos["saldo_sin_usar"]), Decimal("0"))
        self.assertEqual(Decimal(datos["detalle"][0]["monto_faltante"]), Decimal("1347500"))

    def test_rechaza_archivo_del_otro_tipo_y_distribucion(self):
        for libro in (libro_municipal(LIQUIDACION), Workbook()):
            with self.subTest(titulo=libro.active["A2"].value), self.assertRaisesRegex(ValueError, "formato"):
                leer_documento(self.guardar(libro), PLAN, metadatos=METADATOS)

    def test_rechaza_importe_base_ilegible(self):
        libro = libro_municipal(PLAN)
        libro.active["J15"] = "sin precio"
        with self.assertRaisesRegex(ValueError, "J15"):
            leer_documento(self.guardar(libro), PLAN, metadatos=METADATOS)

    def test_rechaza_importe_base_ausente_sin_excepcion_interna(self):
        libro = libro_municipal(PLAN)
        libro.active["J15"] = None
        with self.assertRaisesRegex(ValueError, "número válido"):
            leer_documento(self.guardar(libro), PLAN, metadatos=METADATOS)

    def test_rechaza_total_que_no_coincide_con_detalle(self):
        libro = libro_municipal(PLAN)
        libro.active["K19"] = 1
        with self.assertRaisesRegex(ValueError, "K19"):
            leer_documento(self.guardar(libro), PLAN, metadatos=METADATOS)

    def test_plantilla_existente_sigue_funcionando(self):
        libro = Workbook()
        libro.active.title = "Datos"
        for campo, valor in {
            **METADATOS, "tipo_beneficiario": "junta", "periodo": "2022 - 2023",
            "descripcion": "Compra de equipo", "monto_solicitado": 200,
        }.items():
            libro.active.append([campo, valor])
        detalle = libro.create_sheet("Detalle")
        detalle.append(["descripcion", "proveedor", "proforma", "cantidad", "precio_unitario", "subtotal"])
        detalle.append(["Equipo", "Proveedor", "001", 2, 100, 200])
        self.assertEqual(leer_documento(self.guardar(libro), PLAN)["tipo_beneficiario"], "junta")
