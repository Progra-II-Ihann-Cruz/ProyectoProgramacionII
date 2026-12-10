"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: distribucion_controller.py
Goals........: Expose eligibility evaluation and allocation calculation through Flask
Professor....: Jorge Ruiz (york)
Student......: Kener Rivas Amador
================================================================================================"""

from flask import jsonify, request

from services.distribucion_service import calcular_distribucion, generar_resultados


def calcular_fondos():
    datos = request.get_json(silent=True)
    try:
        return jsonify(calcular_distribucion(datos)), 200
    except ValueError as error:
        return jsonify({'estado': 'error', 'mensaje': str(error)}), 400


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
