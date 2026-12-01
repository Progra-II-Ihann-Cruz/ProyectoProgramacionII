
from datetime import date

from flask import Flask, jsonify, abort, make_response, request
from flask_cors import CORS
from pymongo.errors import DuplicateKeyError, PyMongoError

from controllers.junta_controller import consultar_junta, consultar_juntas, registrar_junta
from controllers.junta_controller import actualizar_junta
from database.conexion import contextDB
from models.hogar import Hogar, buscar_hogar, listar_hogares
from models.institucion import Institucion, buscar_institucion, listar_instituciones



app = Flask(__name__)
CORS(app)
app.add_url_rule('/api/juntas', view_func=registrar_junta, methods=['POST'])
app.add_url_rule('/api/juntas', view_func=consultar_juntas, methods=['GET'])
app.add_url_rule('/api/juntas/<string:codigo>', view_func=consultar_junta, methods=['GET'])
app.add_url_rule('/api/juntas/<string:codigo>', view_func=actualizar_junta, methods=['PUT'])



@app.errorhandler(503)
def servicio_no_disponible(error):
    return make_response(jsonify({
        'estado': 'error',
        'mensaje': 'No se pudo conectar con MongoDB.'
    }), 503)



@app.route('/api/estado', methods=['GET'])
def estado_api():
    data = {
        'estado': 'ok',
        'mensaje': 'La API está funcionando.'
    }
    return jsonify(data), 200


@app.route('/api/estado/bd', methods=['GET'])
def estado_bd():
    try:
        db = contextDB()
        db.command('ping')
        data = {
            'estado': 'ok',
            'mensaje': 'Conexión con MongoDB exitosa.'
        }
    except PyMongoError as expc:
        print(expc)
        abort(503)

    return jsonify(data), 200


def preparar_entidad_con_directiva(datos, campos_extra):
    campos = (
        'nombre', 'personeria_juridica', 'vencimiento_personeria',
        'distrito', 'ubicacion', 'telefono', 'correo', 'banco',
        'cuenta_corriente',
        'nombre_presidente', 'cedula_presidente', 'telefono_presidente', 'correo_presidente',
        'nombre_tesorero', 'cedula_tesorero', 'telefono_tesorero', 'correo_tesorero'
    ) + campos_extra
    for campo in campos:
        valor = datos.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f'El campo {campo} requiere texto.')
        datos[campo] = valor.strip()

    vencimiento = datos['vencimiento_personeria']
    try:
        if date.fromisoformat(vencimiento).isoformat() != vencimiento:
            raise ValueError('Formato de fecha incorrecto')
    except ValueError:
        raise ValueError('Usá AAAA-MM-DD para el vencimiento.')

    directiva = {}
    for cargo in ('presidente', 'tesorero'):
        directiva[cargo] = {
            'nombre': datos[f'nombre_{cargo}'],
            'cedula': datos[f'cedula_{cargo}'],
            'telefono': datos[f'telefono_{cargo}'],
            'correo': datos[f'correo_{cargo}']
        }

    return {
        'nombre': datos['nombre'],
        'personeria': datos['personeria_juridica'],
        'vencimiento': vencimiento,
        'distrito': datos['distrito'],
        'ubicacion': datos['ubicacion'],
        'telefonos': [datos['telefono']],
        'correos': [datos['correo']],
        'cuentas': [{'banco': datos['banco'], 'numero_cuenta': datos['cuenta_corriente']}],
        'presidente': directiva['presidente'],
        'tesorero': directiva['tesorero']
    }


def preparar_institucion(datos):
    if not isinstance(datos, dict):
        raise ValueError('Enviá los datos de la institución como JSON.')

    datos_base = preparar_entidad_con_directiva(datos, ('descripcion_funciones',))
    return Institucion(
        **datos_base, descripcion_funciones=datos['descripcion_funciones']
    )


@app.route('/api/instituciones', methods=['POST'])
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


@app.route('/api/instituciones', methods=['GET'])
def consultar_instituciones():
    try:
        instituciones = listar_instituciones()
    except PyMongoError as error:
        print(error)
        abort(503)

    return jsonify(instituciones), 200


@app.route('/api/instituciones/<string:codigo>', methods=['GET'])
def consultar_institucion(codigo):
    try:
        institucion = buscar_institucion(codigo)
    except PyMongoError as error:
        print(error)
        abort(503)

    if institucion is None:
        return jsonify({'mensaje': 'No se encontró una institución con ese código.'}), 404

    return jsonify(institucion), 200


@app.route('/api/instituciones/<string:codigo>', methods=['PUT'])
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
        actualizada = institucion.actualizar()
    except PyMongoError as error:
        print(error)
        abort(503)

    if not actualizada:
        return jsonify({'mensaje': 'No se encontró una institución con ese código.'}), 404

    return jsonify({'mensaje': 'Institución actualizada.', 'codigo': institucion.codigo}), 200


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


@app.route('/api/hogares', methods=['POST'])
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


@app.route('/api/hogares', methods=['GET'])
def consultar_hogares():
    try:
        hogares = listar_hogares()
    except PyMongoError as error:
        print(error)
        abort(503)

    return jsonify(hogares), 200


@app.route('/api/hogares/<string:codigo>', methods=['GET'])
def consultar_hogar(codigo):
    try:
        hogar = buscar_hogar(codigo)
    except PyMongoError as error:
        print(error)
        abort(503)

    if hogar is None:
        return jsonify({'mensaje': 'No se encontró un hogar con ese código.'}), 404

    return jsonify(hogar), 200


@app.route('/api/hogares/<string:codigo>', methods=['PUT'])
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


if __name__ == '__main__':
    HOST = '127.0.0.1'
    PORT = 5000
    app.run(host=HOST, port=PORT, debug=True)
