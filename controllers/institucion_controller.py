"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: institucion_controller.py
Goals........: Send institution data from the form to the API
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales; Jefferson Ortega Gómez
================================================================================================"""

def guardar(cliente, datos):
    cliente.guardar("/api/instituciones", datos)