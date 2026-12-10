"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: datos_maestros_vista.py
Goals........: Connect master data forms to the API and adapt responses for editing
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

RUTAS = {
    "Juntas": "/api/juntas",
    "Instituciones": "/api/instituciones",
    "Hogares": "/api/hogares",
    "Parámetros": "/api/parametros",
    "Beneficio anual": "/api/beneficios",
}


def enviar_formulario(ruta, cliente, datos=None, *, metodo="POST", clave=None):
    registro = cliente.solicitar(metodo, ruta, clave, datos)

    if metodo != "GET" or ruta not in ("/api/instituciones", "/api/hogares"):
        return registro
    if not isinstance(registro, dict):
        return registro

    # Los formularios usan los mismos nombres de campos que el POST de Ihann.
    datos_formulario = dict(registro)
    datos_formulario["personeria_juridica"] = registro.get("personeria") or registro["codigo"]
    datos_formulario["vencimiento_personeria"] = registro.get("vencimiento")
    telefonos = registro.get("telefonos") or []
    correos = registro.get("correos") or []
    cuentas = registro.get("cuentas") or []
    cuenta = cuentas[0] if cuentas else {}
    datos_formulario["telefono"] = telefonos[0] if telefonos else None
    datos_formulario["correo"] = correos[0] if correos else None
    datos_formulario["banco"] = cuenta.get("banco")
    datos_formulario["cuenta_corriente"] = cuenta.get("numero_cuenta")

    for cargo in ("presidente", "tesorero"):
        persona = registro.get(cargo) or {}
        for campo in ("nombre", "cedula", "telefono", "correo"):
            datos_formulario[f"{campo}_{cargo}"] = persona.get(campo)

    return datos_formulario
