"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: junta_vista_controller.py
Goals........: Prepare school board form data for the API
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

def guardar(cliente, datos):
    cliente.guardar("/api/juntas", {
        "codigo": datos["codigo"],
        "nombre": datos["nombre"],
        "personeria": datos["personeria_juridica"],
        "vencimiento": datos["vencimiento_personeria"],
        "distrito": datos["distrito"],
        "ubicacion": datos["ubicacion"],
        "telefonos": [datos["telefono"]],
        "correos": [],
        "cuentas": [{"banco": datos["banco"], "numero_cuenta": datos["cuenta_corriente"]}],
        "director": datos["nombre_director"],
        "anio_matricula": datos["anio_matricula"],
        "cantidad_alumnos": datos["cantidad_alumnos"],
    })
