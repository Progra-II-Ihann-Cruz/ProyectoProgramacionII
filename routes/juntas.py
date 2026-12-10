"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: juntas.py
Goals........: Register school board endpoints in Flask
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from flask import Blueprint

from controllers.junta_controller import (
    actualizar_junta, consultar_junta, consultar_juntas, registrar_junta
)


juntas = Blueprint('juntas', __name__)
juntas.add_url_rule('/api/juntas', view_func=registrar_junta, methods=['POST'])
juntas.add_url_rule('/api/juntas', view_func=consultar_juntas, methods=['GET'])
juntas.add_url_rule('/api/juntas/<string:codigo>', view_func=consultar_junta, methods=['GET'])
juntas.add_url_rule('/api/juntas/<string:codigo>', view_func=actualizar_junta, methods=['PUT'])
