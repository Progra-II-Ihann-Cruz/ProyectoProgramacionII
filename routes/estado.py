from flask import Blueprint, abort, jsonify
from pymongo.errors import PyMongoError

from database.conexion import contextDB


estado = Blueprint('estado', __name__)


@estado.route('/api/estado', methods=['GET'])
def estado_api():
    data = {
        'estado': 'ok',
        'mensaje': 'La API está funcionando.'
    }
    return jsonify(data), 200


@estado.route('/api/estado/bd', methods=['GET'])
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
