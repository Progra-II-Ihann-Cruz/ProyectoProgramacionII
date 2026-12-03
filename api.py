from flask import Flask, abort, jsonify, make_response
from flask_cors import CORS
from pymongo.errors import PyMongoError

from controllers.datos_maestros_api import datos_maestros
from controllers.junta_api import (
    consultar_junta,
    consultar_juntas,
    eliminar_junta,
    modificar_junta,
    registrar_junta,
)
from database.conexion import contextDB


app = Flask(__name__)
CORS(app)

app.register_blueprint(datos_maestros)

app.add_url_rule('/api/juntas', view_func=registrar_junta, methods=['POST'])
app.add_url_rule('/api/juntas', view_func=consultar_juntas, methods=['GET'])
app.add_url_rule('/api/juntas/<string:codigo>', view_func=consultar_junta, methods=['GET'])
app.add_url_rule('/api/juntas/<string:codigo>', view_func=modificar_junta, methods=['PUT'])
app.add_url_rule('/api/juntas/<string:codigo>', view_func=eliminar_junta, methods=['DELETE'])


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


if __name__ == '__main__':
    HOST = '127.0.0.1'
    PORT = 5000
    app.run(host=HOST, port=PORT, debug=True)
