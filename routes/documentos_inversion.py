"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: documentos_inversion.py
Goals........: Expose registration and queries for investment plans and liquidations
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from flask import Blueprint, abort, jsonify, request
from pymongo.errors import DuplicateKeyError, PyMongoError

from models.documento_inversion import COLECCIONES
from models.liquidacion import Liquidacion
from models.plan_inversion import PlanInversion


documentos_inversion = Blueprint('documentos_inversion', __name__)


def registrar_documento(modelo):
    try:
        documento = modelo(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400

    try:
        guardado = documento.guardar()
    except DuplicateKeyError:
        return jsonify({'mensaje': 'Ya existe un documento de ese tipo para ese beneficiario y año.'}), 409
    except PyMongoError as error:
        print(error)
        abort(503)

    if not guardado:
        return jsonify({'mensaje': 'No se encontró el beneficiario indicado.'}), 404
    return jsonify({
        'mensaje': 'Documento registrado.',
        **documento.clave,
        'estado_plazo': documento.estado_plazo
    }), 201


def consultar_documento(modelo, tipo, codigo, anio):
    if tipo not in COLECCIONES:
        return jsonify({'mensaje': 'El tipo de beneficiario debe ser junta, institucion u hogar.'}), 400

    try:
        documento = modelo.buscar(tipo, codigo, anio)
    except PyMongoError as error:
        print(error)
        abort(503)

    if documento is None:
        return jsonify({'mensaje': 'No se encontró el documento.'}), 404
    return jsonify(documento), 200


@documentos_inversion.route('/api/planes-inversion', methods=['POST'])
def registrar_plan_inversion():
    return registrar_documento(PlanInversion)


@documentos_inversion.route('/api/liquidaciones', methods=['POST'])
def registrar_liquidacion():
    return registrar_documento(Liquidacion)


@documentos_inversion.route(
    '/api/planes-inversion/<string:tipo>/<int(min=1000,max=9999):anio>/<path:codigo>',
    methods=['GET']
)
def consultar_plan_inversion(tipo, anio, codigo):
    return consultar_documento(PlanInversion, tipo, codigo, anio)


@documentos_inversion.route(
    '/api/liquidaciones/<string:tipo>/<int(min=1000,max=9999):anio>/<path:codigo>',
    methods=['GET']
)
def consultar_liquidacion(tipo, anio, codigo):
    return consultar_documento(Liquidacion, tipo, codigo, anio)
