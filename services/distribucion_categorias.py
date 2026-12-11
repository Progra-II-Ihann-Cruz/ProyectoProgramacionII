"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: distribucion_categorias.py
Goals........: Calculate care home and institution distributions using MongoDB records
Professor....: Jorge Ruiz (york)
Student......: Kener Rivas Amador
================================================================================================"""

from decimal import Decimal, localcontext

from models.distribucion import leer_datos_distribucion
from models.liquidacion import Liquidacion
from models.plan_inversion import PlanInversion
from services.distribucion_juntas import entrega_en_plazo
from services.distribucion_service import calcular_distribucion, calcular_fondos_por_tipo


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
        })

    monto_beneficio = Decimal(str(beneficio['monto']))
    clave = 'hogares' if tipo == 'hogar' else 'instituciones'
    with localcontext() as precision:
        precision.prec = 64
        fondo = calcular_fondos_por_tipo(monto_beneficio)[clave]
        calculo = calcular_distribucion({
            'presupuesto': str(fondo),
            'porcentajes': dict.fromkeys(('juntas', 'hogares', 'instituciones'), 0) | {clave: 100},
            clave: padron,
        })
    for registro in calculo['asignaciones'] + calculo['rechazos']:
        plan = planes.get(registro.get('codigo'))
        registro['monto_solicitado'] = str(plan['monto_solicitado']) if plan else None
    calculo.update({
        'anio': anio,
        'tipo_beneficiario': tipo,
        'beneficio_anual': f'{monto_beneficio:.2f}',
        'fondo_categoria': str(fondo),
    })
    return calculo
