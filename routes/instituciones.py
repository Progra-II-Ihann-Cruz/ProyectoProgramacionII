"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: instituciones.py
Goals........: Expose registration, queries and updates for institutions
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from flask import Blueprint, abort, jsonify, request
from pymongo.errors import DuplicateKeyError, PyMongoError

from models.institucion import Institucion, buscar_institucion, listar_instituciones
from routes.validacion import preparar_entidad_con_directiva

from services.distribucion_service import INSTITUTION_FIXED_PERCENTAGES


instituciones = Blueprint('instituciones', __name__)


def preparar_institucion(datos):
    if not isinstance(datos, dict):
        raise ValueError('Enviá los datos de la institución como JSON.')

    datos_base = preparar_entidad_con_directiva(datos, ('descripcion_funciones',))
    categoria = datos.get('categoria_distribucion', 'otra')
    if categoria not in (*INSTITUTION_FIXED_PERCENTAGES, 'otra'):
        raise ValueError('La categoría de distribución institucional no es válida.')
    return Institucion(
        **datos_base, descripcion_funciones=datos['descripcion_funciones'],
        categoria_distribucion=categoria
    )


@instituciones.route('/api/instituciones', methods=['POST'])
def registrar_institucion():
    try:
        institucion = preparar_institucion(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400

    try:
        institucion.guardar()
    except DuplicateKeyError:
        return jsonify({'mensaje': 'Ya existe una institución con esa personería.'}), 409
    except PyMongoError as error:
        print(error)
        abort(503)

    return jsonify({'mensaje': 'Institución registrada.', 'codigo': institucion.codigo}), 201


@instituciones.route('/api/instituciones', methods=['GET'])
def consultar_instituciones():
    try:
        instituciones = listar_instituciones()
    except PyMongoError as error:
        print(error)
        abort(503)

    return jsonify(instituciones), 200


@instituciones.route('/api/instituciones/<string:codigo>', methods=['GET'])
def consultar_institucion(codigo):
    try:
        institucion = buscar_institucion(codigo)
    except PyMongoError as error:
        print(error)
        abort(503)

    if institucion is None:
        return jsonify({'mensaje': 'No se encontró una institución con ese código.'}), 404

    return jsonify(institucion), 200


@instituciones.route('/api/instituciones/<string:codigo>', methods=['PUT'])
def actualizar_institucion(codigo):
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({'mensaje': 'Enviá los datos de la institución como JSON.'}), 400

    datos.setdefault('personeria_juridica', codigo)
    try:
        institucion = preparar_institucion(datos)
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400

    if institucion.codigo != codigo:
        return jsonify({'mensaje': 'La personería debe coincidir con el código de la URL.'}), 400

    try:
        actualizada = institucion.actualizar(conservar_categoria='categoria_distribucion' not in datos)
    except PyMongoError as error:
        print(error)
        abort(503)

    if not actualizada:
        return jsonify({'mensaje': 'No se encontró una institución con ese código.'}), 404

    return jsonify({'mensaje': 'Institución actualizada.', 'codigo': institucion.codigo}), 200
