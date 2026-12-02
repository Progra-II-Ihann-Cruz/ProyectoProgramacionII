from flask import Flask, jsonify, make_response
from flask_cors import CORS

from routes.estado import estado
from routes.hogares import hogares
from routes.instituciones import instituciones
from routes.juntas import juntas


app = Flask(__name__)
CORS(app)

app.register_blueprint(estado)
app.register_blueprint(juntas)
app.register_blueprint(instituciones)
app.register_blueprint(hogares)


@app.errorhandler(503)
def servicio_no_disponible(error):
    return make_response(jsonify({
        'estado': 'error',
        'mensaje': 'No se pudo conectar con MongoDB.'
    }), 503)


if __name__ == '__main__':
    HOST = '127.0.0.1'
    PORT = 5000
    app.run(host=HOST, port=PORT, debug=True)
