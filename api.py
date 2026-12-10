"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: api.py
Goals........: Configure Flask, register API routes and handle service errors
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales; Kener Rivas Amador
================================================================================================"""

from flask import Flask, jsonify, make_response
from flask_cors import CORS

from controllers.distribucion_controller import calcular_fondos, evaluar_distribucion
from routes.beneficios import beneficios
from routes.distribuciones import distribuciones
from routes.documentos_inversion import documentos_inversion
from routes.estado import estado
from routes.hogares import hogares
from routes.instituciones import instituciones
from routes.juntas import juntas
from routes.parametros import parametros


app = Flask(__name__)
CORS(app)

app.register_blueprint(estado)
app.register_blueprint(juntas)
app.register_blueprint(instituciones)
app.register_blueprint(hogares)
app.register_blueprint(parametros)
app.register_blueprint(beneficios)
app.register_blueprint(documentos_inversion)
app.register_blueprint(distribuciones)

app.add_url_rule(
    '/api/distribucion/evaluar', view_func=evaluar_distribucion, methods=['POST']
)

app.add_url_rule(
    '/api/distribucion/calcular', view_func=calcular_fondos, methods=['POST']
)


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
