"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: parametros.py
Goals........: Expose registration, queries and updates for budget year parameters
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from flask import Blueprint, abort, jsonify, request
from pymongo.errors import DuplicateKeyError, PyMongoError

from models.parametro import Parametro, buscar_parametro, listar_parametros


parametros = Blueprint('parametros', __name__)


def preparar_parametro(datos):
    if not isinstance(datos, dict):
        raise ValueError('Enviá los parámetros como JSON.')

    return Parametro(
        datos.get('anio'),
        datos.get('inicio_plan'),
        datos.get('fin_plan'),
        datos.get('inicio_liquidacion'),
        datos.get('fin_liquidacion')
    )


@parametros.route('/api/parametros', methods=['POST'])
def registrar_parametro():
    try:
        parametro = preparar_parametro(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400

    try:
        parametro.guardar()
    except DuplicateKeyError:
        return jsonify({'mensaje': 'Ya existen parámetros para ese año.'}), 409
    except PyMongoError as error:
        print(error)
        abort(503)

    return jsonify({'mensaje': 'Parámetros registrados.', 'anio': parametro.anio}), 201


@parametros.route('/api/parametros', methods=['GET'])
def consultar_parametros():
    try:
        return jsonify(listar_parametros()), 200
    except PyMongoError as error:
        print(error)
        abort(503)


@parametros.route('/api/parametros/<int(min=1000,max=9999):anio>', methods=['GET'])
def consultar_parametro(anio):
    try:
        parametro = buscar_parametro(anio)
    except PyMongoError as error:
        print(error)
        abort(503)

    if parametro is None:
        return jsonify({'mensaje': 'No hay parámetros para ese año.'}), 404

    return jsonify(parametro), 200


@parametros.route('/api/parametros/<int(min=1000,max=9999):anio>', methods=['PUT'])
def actualizar_parametro(anio):
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({'mensaje': 'Enviá los parámetros como JSON.'}), 400

    datos.setdefault('anio', anio)
    try:
        parametro = preparar_parametro(datos)
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400

    if parametro.anio != anio:
        return jsonify({'mensaje': 'El año del JSON debe coincidir con el de la URL.'}), 400

    try:
        actualizado = parametro.actualizar()
    except PyMongoError as error:
        print(error)
        abort(503)

    if not actualizado:
        return jsonify({'mensaje': 'No hay parámetros para ese año.'}), 404

    return jsonify({'mensaje': 'Parámetros actualizados.', 'anio': anio}), 200
