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

from models.distribucion import Distribucion, buscar_distribucion, listar_distribuciones
from models.documento_inversion import COLECCIONES


distribuciones = Blueprint('distribuciones', __name__)


@distribuciones.route('/api/distribuciones', methods=['POST'])
def registrar_distribucion():
    try:
        distribucion = Distribucion(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400

    try:
        guardada = distribucion.guardar()
    except DuplicateKeyError:
        return jsonify({'mensaje': 'Ya existe un resultado para ese beneficiario y año.'}), 409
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
