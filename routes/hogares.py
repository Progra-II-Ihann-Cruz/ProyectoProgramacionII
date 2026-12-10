"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: hogares.py
Goals........: Expose registration, queries and updates for care homes
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from flask import Blueprint, abort, jsonify, request
from pymongo.errors import DuplicateKeyError, PyMongoError

from models.hogar import Hogar, buscar_hogar, listar_hogares
from routes.validacion import preparar_entidad_con_directiva


hogares = Blueprint('hogares', __name__)


def preparar_hogar(datos):
    if not isinstance(datos, dict):
        raise ValueError('Enviá los datos del hogar como JSON.')

    datos_base = preparar_entidad_con_directiva(
        datos, ('tipo_poblacion', 'tipo_atencion', 'horario_atencion')
    )
    if datos['tipo_poblacion'] not in ('Personas adultas mayores', 'Infantes', 'Ambas'):
        raise ValueError('Seleccioná un tipo de población válido.')
    if datos['tipo_atencion'] not in ('Temporal', 'Permanente', 'Ambas'):
        raise ValueError('Seleccioná un tipo de atención válido.')

    puntaje = datos.get('puntaje')
    poblacion = datos.get('poblacion_anual')
    if type(puntaje) is not int or not 1 <= puntaje <= 5:
        raise ValueError('El puntaje debe ser un entero del 1 al 5.')
    if type(poblacion) is not int or not 0 <= poblacion < 2**63:
        raise ValueError('La población anual debe ser un entero no negativo válido.')

    return Hogar(
        **datos_base, tipo_poblacion=datos['tipo_poblacion'],
        tipo_atencion=datos['tipo_atencion'], puntaje=puntaje,
        horario_atencion=datos['horario_atencion'], poblacion_anual=poblacion
    )


@hogares.route('/api/hogares', methods=['POST'])
def registrar_hogar():
    try:
        hogar = preparar_hogar(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400

    try:
        hogar.guardar()
    except DuplicateKeyError:
        return jsonify({'mensaje': 'Ya existe un hogar con esa personería.'}), 409
    except PyMongoError as error:
        print(error)
        abort(503)

    return jsonify({'mensaje': 'Hogar registrado.', 'codigo': hogar.codigo}), 201


@hogares.route('/api/hogares', methods=['GET'])
def consultar_hogares():
    try:
        hogares = listar_hogares()
    except PyMongoError as error:
        print(error)
        abort(503)

    return jsonify(hogares), 200


@hogares.route('/api/hogares/<string:codigo>', methods=['GET'])
def consultar_hogar(codigo):
    try:
        hogar = buscar_hogar(codigo)
    except PyMongoError as error:
        print(error)
        abort(503)

    if hogar is None:
        return jsonify({'mensaje': 'No se encontró un hogar con ese código.'}), 404

    return jsonify(hogar), 200


@hogares.route('/api/hogares/<string:codigo>', methods=['PUT'])
def actualizar_hogar(codigo):
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({'mensaje': 'Enviá los datos del hogar como JSON.'}), 400

    datos.setdefault('personeria_juridica', codigo)
    try:
        hogar = preparar_hogar(datos)
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400

    if hogar.codigo != codigo:
        return jsonify({'mensaje': 'La personería debe coincidir con el código de la URL.'}), 400

    try:
        actualizado = hogar.actualizar()
    except PyMongoError as error:
        print(error)
        abort(503)

    if not actualizado:
        return jsonify({'mensaje': 'No se encontró un hogar con ese código.'}), 404

    return jsonify({'mensaje': 'Hogar actualizado.', 'codigo': hogar.codigo}), 200
