"""Cálculo de hogares e instituciones con insumos anuales de MongoDB."""

from decimal import Decimal, ROUND_HALF_UP

from models.distribucion import leer_datos_distribucion
from models.liquidacion import Liquidacion
from models.plan_inversion import PlanInversion
from services.distribucion_juntas import entrega_en_plazo
from services.distribucion_service import DEFAULT_PERCENTAGES, calcular_distribucion


def calcular_categoria(beneficio, parametros_plan, parametros_liquidacion, tipo):
    if tipo not in ('hogar', 'institucion'):
        raise ValueError('La categoría debe ser hogar o institucion.')
    anio = beneficio['anio']
    beneficiarios, planes, liquidaciones = leer_datos_distribucion(tipo, anio)
    padron = []
    for beneficiario in beneficiarios:
        codigo = beneficiario['codigo']
        plan = planes.get(codigo)
        liquidacion = liquidaciones.get(codigo)
        requisitos = [
            {'nombre': 'Tener personería vigente', 'cumple': bool(beneficiario.get('vencimiento'))},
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
        requisitos.append({
            'nombre': 'Presentar la liquidación del período anterior dentro del plazo',
            'cumple': liquidacion_en_plazo,
        })
        padron.append({
            **beneficiario,
            'requisitos': requisitos,
            'periodo_anterior_liquidado': liquidacion_en_plazo,
            'plan': plan,
        })

    monto_beneficio = Decimal(str(beneficio['monto']))
    fondo = monto_beneficio * DEFAULT_PERCENTAGES['hogares' if tipo == 'hogar' else 'instituciones'] / 100
    fondo = fondo.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    clave = 'hogares' if tipo == 'hogar' else 'instituciones'
    calculo = calcular_distribucion({
        'presupuesto': str(fondo),
        'porcentajes': {'juntas': 0, 'hogares': 100 if tipo == 'hogar' else 0,
                        'instituciones': 100 if tipo == 'institucion' else 0},
        clave: padron,
    })
    for registro in calculo['asignaciones'] + calculo['rechazos']:
        plan = planes.get(registro.get('codigo'))
        registro['monto_solicitado'] = str(plan['monto_solicitado']) if plan else None
    calculo.update({
        'anio': anio,
        'tipo_beneficiario': tipo,
        'beneficio_anual': str(monto_beneficio.quantize(Decimal('0.01'))),
        'fondo_categoria': str(fondo),
    })
    return calculo
