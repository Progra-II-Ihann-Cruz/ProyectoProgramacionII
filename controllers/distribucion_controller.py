from flask import jsonify, request

from services.distribucion_service import generar_resultados


def evaluar_distribucion():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({
            'estado': 'error',
            'mensaje': 'Enviá un objeto JSON con la lista solicitudes.'
        }), 400

    solicitudes = datos.get('solicitudes')
    if not isinstance(solicitudes, list):
        return jsonify({
            'estado': 'error',
            'mensaje': 'El campo solicitudes debe ser una lista JSON.'
        }), 400

    return jsonify(generar_resultados(solicitudes)), 200
