"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: distribuciones.py
Goals........: Expose operations to store and query distribution results
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from flask import Blueprint, abort, jsonify, request
from pymongo.errors import DuplicateKeyError, PyMongoError

from models.beneficio import buscar_beneficio
from models.distribucion import (
    Distribucion, buscar_distribucion, guardar_distribucion_categoria, guardar_distribucion_juntas,
    guardar_resultados_por_categoria, leer_datos_distribucion, listar_distribuciones,
)
from models.documento_inversion import COLECCIONES, datos_json
from models.parametro import buscar_parametro
from services.distribucion_juntas import calcular_juntas
from services.distribucion_categorias import calcular_categoria


distribuciones = Blueprint('distribuciones', __name__)


@distribuciones.route('/api/distribucion/insumos/<string:tipo>/<int(min=1000,max=9999):anio>')
def consultar_insumos_distribucion(tipo, anio):
    if tipo not in COLECCIONES:
        return jsonify({'mensaje': 'El tipo de beneficiario debe ser junta, institucion u hogar.'}), 400

    try:
        beneficio = buscar_beneficio(anio)
        parametros = buscar_parametro(anio)
        parametros_anterior = buscar_parametro(anio - 1)
        beneficiarios, planes, liquidaciones = leer_datos_distribucion(tipo, anio)
    except PyMongoError as error:
        print(error)
        abort(503)

    return jsonify({
        'anio': anio,
        'tipo_beneficiario': tipo,
        'beneficio': beneficio,
        'parametros': parametros,
        'parametros_anterior': parametros_anterior,
        'beneficiarios': [
            {
                **fila,
                'plan': datos_json(planes[fila['codigo']]) if fila['codigo'] in planes else None,
                'liquidacion_anterior': (
                    datos_json(liquidaciones[fila['codigo']]) if fila['codigo'] in liquidaciones else None
                ),
            }
            for fila in beneficiarios
        ],
    }), 200


@distribuciones.route('/api/distribuciones/lotes/<string:tipo>/<int(min=1000,max=9999):anio>', methods=['POST'])
def registrar_lote_distribucion(tipo, anio):
    if tipo not in ('hogar', 'institucion'):
        return jsonify({'mensaje': 'El lote debe corresponder a hogar o institucion.'}), 400

    datos = request.get_json(silent=True)
    resultados = datos.get('resultados') if isinstance(datos, dict) else None
    try:
        guardados = guardar_resultados_por_categoria(tipo, anio, resultados)
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400
    except PyMongoError as error:
        print(error)
        abort(503)

    if guardados is None:
        return jsonify({'mensaje': 'Uno o más beneficiarios del lote no existen en esa categoría.'}), 404
    if not guardados:
        return jsonify({'mensaje': 'Ese año ya tiene resultados individuales para esa categoría.'}), 409
    return jsonify({'anio': anio, 'tipo_beneficiario': tipo, 'resultados_guardados': len(resultados)}), 200


@distribuciones.route('/api/distribucion/juntas/calcular', methods=['POST'])
def calcular_distribucion_juntas():
    return procesar_distribucion_juntas(guardar=False)


@distribuciones.route('/api/distribucion/juntas/guardar', methods=['POST'])
def registrar_distribucion_juntas():
    return procesar_distribucion_juntas(guardar=True)


@distribuciones.route('/api/distribucion/<string:tipo>/calcular', methods=['POST'])
def calcular_distribucion_categoria(tipo):
    return procesar_distribucion_categoria(tipo, guardar=False)


@distribuciones.route('/api/distribucion/<string:tipo>/guardar', methods=['POST'])
def registrar_distribucion_categoria(tipo):
    return procesar_distribucion_categoria(tipo, guardar=True)


def procesar_distribucion_categoria(tipo, guardar):
    if tipo not in ('hogar', 'institucion'):
        return jsonify({'mensaje': 'La categoría debe ser hogar o institucion.'}), 400
    datos = request.get_json(silent=True)
    anio = datos.get('anio') if isinstance(datos, dict) else None
    if type(anio) is not int or not 1000 <= anio <= 9999:
        return jsonify({'mensaje': 'Enviá anio como un entero de cuatro dígitos.'}), 400
    try:
        beneficio = buscar_beneficio(anio)
        if beneficio is None:
            return jsonify({'mensaje': f'No hay beneficio anual registrado para {anio}.'}), 404
        parametros_plan = buscar_parametro(anio)
        parametros_liquidacion = buscar_parametro(anio - 1)
        if parametros_plan is None or parametros_liquidacion is None:
            return jsonify({
                'mensaje': f'Configurá los parámetros de {anio} y {anio - 1} antes de calcular.'
            }), 409
        calculo = calcular_categoria(beneficio, parametros_plan, parametros_liquidacion, tipo)
        if guardar:
            if not guardar_distribucion_categoria(calculo):
                return jsonify({'mensaje': 'Ese año ya tiene resultados individuales para esa categoría.'}), 409
            calculo['resultados_guardados'] = calculo['resumen']['total']
        return jsonify(calculo), 200
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400
    except PyMongoError as error:
        print(error)
        abort(503)


def procesar_distribucion_juntas(guardar):
    datos = request.get_json(silent=True)
    anio = datos.get('anio') if isinstance(datos, dict) else None
    if type(anio) is not int or not 1000 <= anio <= 9999:
        return jsonify({'mensaje': 'Enviá anio como un entero de cuatro dígitos.'}), 400

    try:
        beneficio = buscar_beneficio(anio)
        if beneficio is None:
            return jsonify({'mensaje': f'No hay beneficio anual registrado para {anio}.'}), 404

        parametros_plan = buscar_parametro(anio)
        parametros_liquidacion = buscar_parametro(anio - 1)
        if parametros_plan is None or parametros_liquidacion is None:
            return jsonify({
                'mensaje': f'Configurá los parámetros de {anio} y {anio - 1} antes de calcular.'
            }), 409

        calculo = calcular_juntas(beneficio, parametros_plan, parametros_liquidacion)
        if guardar:
            if not guardar_distribucion_juntas(calculo):
                return jsonify({
                    'mensaje': 'Ese año ya tiene resultados de juntas registrados individualmente.'
                }), 409
            calculo['resultados_guardados'] = calculo['resumen']['total']
        return jsonify(calculo), 200
    except PyMongoError as error:
        print(error)
        abort(503)


@distribuciones.route('/api/distribuciones', methods=['POST'])
def registrar_distribucion():
    try:
        distribucion = Distribucion(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400

    try:
        guardada = distribucion.guardar()
    except DuplicateKeyError:
        return jsonify({'mensaje': 'Ya existe un resultado individual o un reparto de esa categoría para ese año.'}), 409
    except PyMongoError as error:
        print(error)
        abort(503)

    if not guardada:
        return jsonify({'mensaje': 'No se encontró el beneficiario indicado.'}), 404
    return jsonify({'mensaje': 'Resultado registrado.', **distribucion.clave}), 201


@distribuciones.route('/api/distribuciones/<int(min=1000,max=9999):anio>', methods=['GET'])
def consultar_distribuciones(anio):
    try:
        return jsonify(listar_distribuciones(anio)), 200
    except PyMongoError as error:
        print(error)
        abort(503)


@distribuciones.route(
    '/api/distribuciones/<string:tipo>/<int(min=1000,max=9999):anio>/<path:codigo>',
    methods=['GET']
)
def consultar_distribucion(tipo, anio, codigo):
    if tipo not in COLECCIONES:
        return jsonify({'mensaje': 'El tipo de beneficiario debe ser junta, institucion u hogar.'}), 400

    try:
        resultado = buscar_distribucion(tipo, codigo, anio)
    except PyMongoError as error:
        print(error)
        abort(503)

    if resultado is None:
        return jsonify({'mensaje': 'No se encontró el resultado de distribución.'}), 404
    return jsonify(resultado), 200
