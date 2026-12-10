"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: beneficios.py
Goals........: Expose annual benefit operations through Flask
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from flask import Blueprint, abort, jsonify, request
from pymongo.errors import DuplicateKeyError, PyMongoError

from models.beneficio import Beneficio, buscar_beneficio, listar_beneficios


beneficios = Blueprint('beneficios', __name__)


def preparar_beneficio(datos):
    if not isinstance(datos, dict):
        raise ValueError('Enviá los datos del beneficio como JSON.')
    return Beneficio(datos.get('anio'), datos.get('monto'))


@beneficios.route('/api/beneficios', methods=['POST'])
def registrar_beneficio():
    try:
        beneficio = preparar_beneficio(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400

    try:
        beneficio.guardar()
    except DuplicateKeyError:
        return jsonify({'mensaje': 'Ya existe un beneficio para ese año.'}), 409
    except PyMongoError as error:
        print(error)
        abort(503)

    return jsonify({'mensaje': 'Beneficio registrado.', 'anio': beneficio.anio}), 201


@beneficios.route('/api/beneficios', methods=['GET'])
def consultar_beneficios():
    try:
        return jsonify(listar_beneficios()), 200
    except PyMongoError as error:
        print(error)
        abort(503)


@beneficios.route('/api/beneficios/<int(min=1000,max=9999):anio>', methods=['GET'])
def consultar_beneficio(anio):
    try:
        beneficio = buscar_beneficio(anio)
    except PyMongoError as error:
        print(error)
        abort(503)

    if beneficio is None:
        return jsonify({'mensaje': 'No hay un beneficio para ese año.'}), 404

    return jsonify(beneficio), 200


@beneficios.route('/api/beneficios/<int(min=1000,max=9999):anio>', methods=['PUT'])
def actualizar_beneficio(anio):
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({'mensaje': 'Enviá los datos del beneficio como JSON.'}), 400

    datos.setdefault('anio', anio)
    try:
        beneficio = preparar_beneficio(datos)
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400

    if beneficio.anio != anio:
        return jsonify({'mensaje': 'El año del JSON debe coincidir con el de la URL.'}), 400

    try:
        actualizado = beneficio.actualizar()
    except PyMongoError as error:
        print(error)
        abort(503)

    if not actualizado:
        return jsonify({'mensaje': 'No hay un beneficio para ese año.'}), 404

    return jsonify({'mensaje': 'Beneficio actualizado.', 'anio': anio}), 200
