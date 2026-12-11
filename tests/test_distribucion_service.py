"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: test_distribucion_service.py
Goals........: Test eligibility, allocation and rounding
Professor....: Jorge Ruiz (york)
Student......: Kener Rivas Amador
================================================================================================"""

import unittest
from decimal import Decimal

from services.distribucion_service import calcular_distribucion, calcular_fondos_por_tipo


class DistribucionServiceTest(unittest.TestCase):
    def base(self):
        return {
            'presupuesto': 1000,
            'fecha_evaluacion': '2026-01-31',
            'juntas': [{'codigo': 'J1', 'nombre': 'Junta 1', 'cantidad_alumnos': 100,
                        'vencimiento': '2027-01-01', 'periodo_anterior_liquidado': True}],
            'hogares': [{'codigo': 'H1', 'nombre': 'Hogar 1', 'puntaje': 4,
                         'tipo_atencion': 'Permanente', 'poblacion_anual': 35,
                         'periodo_anterior_liquidado': True}],
            'instituciones': [{'codigo': 'I1', 'nombre': 'Institución 1',
                               'periodo_anterior_liquidado': True}],
        }

    def test_distribuye_50_15_35(self):
        resultado = calcular_distribucion(self.base())
        self.assertEqual(resultado['fondos_por_tipo'], {'juntas': '500.00', 'hogares': '150.00', 'instituciones': '350.00'})
        self.assertEqual(resultado['resumen']['asignado'], '1000.00')

    def test_rechaza_vencimiento_y_liquidacion(self):
        data = self.base()
        data['juntas'][0]['vencimiento'] = '2025-01-01'
        data['hogares'][0]['periodo_anterior_liquidado'] = False
        resultado = calcular_distribucion(data)
        motivos = [motivo for rechazo in resultado['rechazos'] for motivo in rechazo['motivos']]
        self.assertIn('La personería o inscripción está vencida.', motivos)
        self.assertIn('No se comprobó la liquidación del período anterior.', motivos)

    def test_categoria_sin_elegibles_conserva_fondos_pendientes(self):
        data = self.base()
        data['juntas'][0]['periodo_anterior_liquidado'] = False
        resultado = calcular_distribucion(data)
        montos = {item['codigo']: item['monto'] for item in resultado['asignaciones']}
        self.assertEqual(montos, {'H1': '150.00', 'I1': '350.00'})
        self.assertEqual(resultado['pendiente_por_tipo'], {'juntas': '500.00'})
        self.assertEqual(resultado['resumen']['pendiente_asignar'], '500.00')
        self.assertEqual(resultado['resumen']['sobrante_redistribuido'], '350.00')
        self.assertEqual(resultado['resumen']['asignado'], '500.00')

    def test_sin_beneficiarios_todo_el_presupuesto_queda_pendiente(self):
        data = {'presupuesto': '1000.00'}
        resultado = calcular_distribucion(data)
        self.assertEqual(resultado['resumen']['asignado'], '0.00')
        self.assertEqual(resultado['resumen']['pendiente_asignar'], '1000.00')
        self.assertEqual(resultado['resumen']['rechazadas'], 0)
        self.assertEqual(resultado['asignaciones'], [])

    def test_porcentajes_invalidos(self):
        data = self.base()
        data['porcentajes'] = {'juntas': 60, 'hogares': 15, 'instituciones': 35}
        with self.assertRaises(ValueError):
            calcular_distribucion(data)

    def test_acepta_liquidacion_del_excel_si_los_totales_cuadran(self):
        data = self.base()
        data['juntas'][0].pop('periodo_anterior_liquidado')
        data['juntas'][0]['liquidacion_anterior'] = {
            'monto_otorgado': 100, 'monto_aplicado': 80, 'saldo_sin_usar': 20
        }
        resultado = calcular_distribucion(data)
        self.assertIn('J1', resultado['elegibilidad']['juntas'])

    def test_rechaza_entrega_fuera_de_plazo(self):
        data = self.base()
        data['juntas'][0].update({'fecha_limite': '2026-01-10', 'fecha_entrega': '2026-01-11'})
        resultado = calcular_distribucion(data)
        motivos = resultado['rechazos'][0]['motivos']
        self.assertIn('La entrega fue registrada después del plazo.', motivos)

    def test_requisitos_invalidos_se_reportan_como_rechazo(self):
        data = self.base()
        data['juntas'][0]['requisitos'] = 5
        resultado = calcular_distribucion(data)
        self.assertIn('Los requisitos deben ser una lista.', resultado['rechazos'][0]['motivos'])

    def test_redondeo_mantiene_presupuesto_total(self):
        data = self.base()
        data['presupuesto'] = '0.05'
        resultado = calcular_distribucion(data)
        self.assertEqual(resultado['resumen']['asignado'], '0.05')

    def test_hogares_distribuye_por_puntos_personas_disponibilidad_e_igualdad(self):
        data = self.base()
        data['hogares'] = [
            {'codigo': 'H1', 'nombre': 'Hogar 1', 'puntaje': 1, 'tipo_atencion': 'Temporal',
             'poblacion_anual': 10, 'periodo_anterior_liquidado': True},
            {'codigo': 'H2', 'nombre': 'Hogar 2', 'puntaje': 5, 'tipo_atencion': 'Permanente',
             'poblacion_anual': 30, 'periodo_anterior_liquidado': True},
        ]
        resultado = calcular_distribucion(data)
        montos = {fila['codigo']: fila['monto'] for fila in resultado['asignaciones']
                  if fila['tipo'] == 'hogares'}
        self.assertEqual(sum((Decimal(valor) for valor in montos.values()), Decimal('0')), Decimal('150.00'))
        self.assertEqual(montos, {'H1': '39.75', 'H2': '110.25'})

    def test_reproduce_componentes_de_la_hoja_de_referencia_de_hogares(self):
        datos = {'presupuesto': '700000000.00', 'hogares': [
            {'codigo': f'H{indice}', 'nombre': f'Hogar {indice}', 'puntaje': puntaje,
             'tipo_atencion': atencion, 'poblacion_anual': poblacion, 'periodo_anterior_liquidado': True}
            for indice, (puntaje, atencion, poblacion) in enumerate(
                [(1, 'Permanente', 187), (5, 'Ambas', 335), (3, 'Permanente', 120),
                 (3, 'Permanente', 118), (5, 'Ambas', 125)])
        ]}
        resultado = calcular_distribucion(datos)
        filas = resultado['asignaciones']
        self.assertEqual(resultado['fondos_por_tipo']['hogares'], '105000000.00')
        self.assertEqual(sum(Decimal(fila['monto']) for fila in filas), Decimal('105000000.00'))
        componentes = filas[0]['detalle_componentes']
        self.assertEqual(componentes['puntos'], '1050000.00')
        self.assertEqual(componentes['disponibilidad'], '2100000.00')
        self.assertEqual(componentes['igualitario'], '1470000.00')

    def test_instituciones_aplica_cuota_y_reparte_sobrante_igual(self):
        data = self.base()
        data['instituciones'] = [
            {'codigo': 'I1', 'nombre': 'Deportes', 'categoria_distribucion': 'deportes',
             'periodo_anterior_liquidado': True},
            {'codigo': 'I2', 'nombre': 'Otra', 'categoria_distribucion': 'otra',
             'periodo_anterior_liquidado': True},
        ]
        resultado = calcular_distribucion(data)
        montos = {fila['codigo']: fila['monto'] for fila in resultado['asignaciones']
                  if fila['tipo'] == 'instituciones'}
        self.assertEqual(montos, {'I1': '183.75', 'I2': '166.25'})
        self.assertEqual(resultado['resumen']['sobrante_redistribuido'], '332.50')

    def test_hogar_invalido_no_impide_calcular_el_resto_del_padron(self):
        data = self.base()
        data['hogares'].append({
            'codigo': 'H2', 'nombre': 'Hogar incompleto', 'tipo_atencion': 'Permanente',
            'periodo_anterior_liquidado': True,
        })
        resultado = calcular_distribucion(data)
        self.assertEqual(resultado['elegibilidad']['hogares'], ['H1'])
        self.assertEqual(resultado['rechazos'][0]['codigo'], 'H2')

    def test_fondos_por_tipo_suman_el_presupuesto_con_centavos(self):
        fondos = calcular_fondos_por_tipo(Decimal('0.11'))
        self.assertEqual(sum(fondos.values()), Decimal('0.11'))
        self.assertEqual(fondos['instituciones'], Decimal('0.04'))

    def test_remanente_institucional_conserva_centavos(self):
        data = self.base()
        data['presupuesto'] = '0.17'
        data['porcentajes'] = {'juntas': 0, 'hogares': 0, 'instituciones': 100}
        data['instituciones'] = [
            dict(data['instituciones'][0], codigo=f'I{indice}', categoria_distribucion=categoria)
            for indice, categoria in enumerate(('deportes', 'limpieza_playa', 'parque_marino', 'mantenimiento_vial'))
        ]
        resultado = calcular_distribucion(data)
        filas = [fila for fila in resultado['asignaciones'] if fila['tipo'] == 'instituciones']
        self.assertEqual(sum(Decimal(f['monto']) for f in filas), Decimal('0.17'))
        self.assertTrue(all(Decimal(monto) >= 0 for f in filas for monto in f['detalle_componentes'].values()))


if __name__ == '__main__':
    unittest.main()
