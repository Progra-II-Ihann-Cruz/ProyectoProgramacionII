"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: hogar_controller.py
Goals........: Send care home data from the form to the API
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales; Jefferson Ortega Gómez
================================================================================================"""

def guardar(cliente, datos):
    cliente.guardar("/api/hogares", datos)