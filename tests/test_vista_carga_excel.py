"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: test_vista_carga_excel.py
Goals........: Test beneficiary selection and the Excel upload flow
Professor....: Jorge Ruiz (york)
Student......: Federick Umaña Gutiérrez; Ihann Cruz Rosales
================================================================================================"""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from tests.test_carga_excel import LIQUIDACION, METADATOS, PLAN, libro_municipal
from views.carga_excel import cargar_excel


class VistaCargaExcelTest(TestCase):
    def setUp(self):
        carpeta = TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        ruta = Path(carpeta.name) / "plan.xlsx"
        libro_municipal(PLAN).save(ruta)
        self.cliente = Mock()
        self.cliente.solicitar.return_value = [{
            "codigo": METADATOS["codigo_beneficiario"], "nombre": "Casa de la Cultura"
        }]
        self.dialogo = self.enterContext(patch("views.carga_excel.DialogoMunicipal", create=True))
        self.dialogo.return_value.result = METADATOS.copy()
        self.mensajes = self.enterContext(patch("views.carga_excel.messagebox"))
        self.mensajes.askyesno.return_value = True
        self.archivo = self.enterContext(patch("views.carga_excel.filedialog.askopenfilename", return_value=str(ruta)))

    def test_guarda_con_codigo_registrado_y_no_con_el_del_excel(self):
        cargar_excel(None, self.cliente, PLAN, False)
        self.cliente.solicitar.assert_called_once_with("GET", "/api/instituciones")
        ruta, datos = self.cliente.guardar.call_args.args
        self.assertEqual(ruta, "/api/planes-inversion")
        self.assertEqual(datos["codigo_beneficiario"], METADATOS["codigo_beneficiario"])
        self.assertIn("Ins-001", self.dialogo.call_args.args[1])
        self.assertIn("3196169", self.mensajes.askyesno.call_args.args[1])

    def test_plan_y_liquidacion_de_junta_usan_el_registro_elegido(self):
        for tipo, ruta_api in ((PLAN, "/api/planes-inversion"), (LIQUIDACION, "/api/liquidaciones")):
            with self.subTest(tipo=tipo):
                self.cliente.reset_mock()
                libro = libro_municipal(tipo)
                libro.active["B5"] = "Jun-001"
                libro.active["B6"] = "Liceo de Esparza"
                libro.save(self.archivo.return_value)
                self.cliente.solicitar.return_value = [
                    {"codigo": "JUN-PRUEBA-001", "nombre": "Junta del Liceo de Esparza"}
                ]
                self.dialogo.return_value.result["codigo_beneficiario"] = "JUN-PRUEBA-001"

                cargar_excel(None, self.cliente, tipo, False)

                self.cliente.solicitar.assert_called_once_with("GET", "/api/juntas")
                ruta, datos = self.cliente.guardar.call_args.args
                self.assertEqual(ruta, ruta_api)
                self.assertEqual(datos["tipo_beneficiario"], "junta")
                self.assertEqual(datos["codigo_beneficiario"], "JUN-PRUEBA-001")

    def test_cancelar_dialogo_no_envia(self):
        self.dialogo.return_value.result = None
        cargar_excel(None, self.cliente, PLAN, False)
        self.cliente.guardar.assert_not_called()
        self.mensajes.askyesno.assert_not_called()

    def test_rechazar_confirmacion_no_envia(self):
        self.mensajes.askyesno.return_value = False
        cargar_excel(None, self.cliente, PLAN, False)
        self.cliente.guardar.assert_not_called()

    def test_demo_no_usa_la_api(self):
        cargar_excel(None, self.cliente, PLAN, True)
        self.assertEqual(self.cliente.mock_calls, [])
        self.mensajes.showinfo.assert_called_once()

    def test_fecha_invalida_no_envia(self):
        self.dialogo.return_value.result["fecha_entrega"] = "2023-02-30"
        cargar_excel(None, self.cliente, PLAN, False)
        self.cliente.guardar.assert_not_called()
        self.mensajes.showerror.assert_called_once()
        self.assertIn("fecha", self.mensajes.showerror.call_args.args[1])

    def test_error_de_api_no_anuncia_exito(self):
        self.cliente.guardar.side_effect = ValueError("Documento duplicado")
        cargar_excel(None, self.cliente, PLAN, False)
        self.mensajes.showinfo.assert_not_called()
        self.assertEqual(self.mensajes.showerror.call_args.args[1], "Documento duplicado")
