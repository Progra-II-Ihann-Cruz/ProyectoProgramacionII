"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: distribucion_juntas.py
Goals........: Calculate school board allocations using annual records from MongoDB
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from decimal import localcontext

from models.distribucion import leer_datos_juntas_distribucion
from models.liquidacion import Liquidacion
from models.plan_inversion import PlanInversion
from services.distribucion_service import calcular_distribucion


def entrega_en_plazo(documento, parametros, campos_plazo):
    inicio, fin = campos_plazo
    fecha = documento.get('fecha_entrega')
    return isinstance(fecha, str) and parametros[inicio] <= fecha <= parametros[fin]


def calcular_juntas(beneficio, parametros_plan, parametros_liquidacion):
    anio = beneficio['anio']
    juntas, planes, liquidaciones = leer_datos_juntas_distribucion(anio)
    padron = []
    for junta in juntas:
        codigo = junta['codigo']
        plan = planes.get(codigo)
        liquidacion = liquidaciones.get(codigo)
        requisitos = [
            {'nombre': 'Tener personería con fecha de vencimiento', 'cumple': bool(junta.get('vencimiento'))},
            {'nombre': 'Tener matrícula registrada mayor que cero',
             'cumple': type(junta.get('cantidad_alumnos')) is int and junta['cantidad_alumnos'] > 0},
            {'nombre': 'Presentar el plan de inversión del año presupuestario', 'cumple': plan is not None},
        ]
        if plan is not None:
            requisitos.append({
                'nombre': 'Presentar el plan de inversión dentro del plazo',
                'cumple': entrega_en_plazo(plan, parametros_plan, PlanInversion.campos_plazo),
            })
        liquidacion_en_plazo = liquidacion is not None and entrega_en_plazo(
            liquidacion, parametros_liquidacion, Liquidacion.campos_plazo
        )
        if liquidacion is not None and not liquidacion_en_plazo:
            requisitos.append({
                'nombre': 'Presentar la liquidación del período anterior dentro del plazo',
                'cumple': False,
            })
        padron.append({
            **junta, 'requisitos': requisitos,
            'periodo_anterior_liquidado': liquidacion_en_plazo,
        })

    with localcontext() as precision:
        precision.prec = 64
        calculo = calcular_distribucion({'presupuesto': beneficio['monto'], 'juntas': padron})
    for grupo in ('asignaciones', 'rechazos'):
        for registro in calculo[grupo]:
            plan = planes.get(registro['codigo'])
            registro['monto_solicitado'] = str(plan['monto_solicitado']) if plan is not None else None

    return {
        'estado': 'ok',
        'anio': anio,
        'fecha_evaluacion': calculo['periodo'],
        'beneficio_anual': calculo['presupuesto'],
        'fondo_juntas': calculo['fondos_por_tipo']['juntas'],
        'resumen': {
            **calculo['resumen'],
            'pendiente_asignar': calculo['pendiente_por_tipo'].get('juntas', '0.00'),
        },
        'asignaciones': calculo['asignaciones'],
        'rechazos': calculo['rechazos'],
    }
