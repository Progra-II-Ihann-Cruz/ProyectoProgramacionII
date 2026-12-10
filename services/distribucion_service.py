"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: distribucion_service.py
Goals........: Evaluate declared requirements and return rejection reasons
Professor....: Jorge Ruiz (york)
Student......: Kener Rivas Amador
================================================================================================

Reglas provisionales para clasificar solicitudes de distribución.

La elegibilidad solo considera requisitos declarados por quien consume la API;
no aplica criterios socioeconómicos o institucionales que el proyecto aún no define.

"""


def _evaluar_solicitud(solicitud, indice):
    if not isinstance(solicitud, dict):
        return None, {
            'indice': indice,
            'codigo': None,
            'motivos': ['La solicitud debe ser un objeto JSON.']
        }

    codigo = solicitud.get('codigo')
    nombre = solicitud.get('nombre')
    requisitos = solicitud.get('requisitos')
    motivos = []

    if not isinstance(codigo, str) or not codigo.strip():
        motivos.append('Falta un código de solicitud válido.')
    if not isinstance(nombre, str) or not nombre.strip():
        motivos.append('Falta el nombre de la persona u organización solicitante.')
    if not isinstance(requisitos, list) or not requisitos:
        motivos.append('Debe incluirse al menos un requisito para evaluar.')
        requisitos = []

    requisitos_evaluados = []
    for numero, requisito in enumerate(requisitos, start=1):
        if not isinstance(requisito, dict):
            motivos.append(f'El requisito {numero} debe ser un objeto.')
            continue
        descripcion = requisito.get('nombre')
        cumple = requisito.get('cumple')
        if not isinstance(descripcion, str) or not descripcion.strip():
            motivos.append(f'El requisito {numero} no tiene un nombre válido.')
            continue
        if type(cumple) is not bool:
            motivos.append(f'El requisito "{descripcion.strip()}" debe indicar cumple como true o false.')
            continue
        requisito_evaluado = {'nombre': descripcion.strip(), 'cumple': cumple}
        requisitos_evaluados.append(requisito_evaluado)
        if not cumple:
            motivos.append(f'No cumple el requisito: {descripcion.strip()}.')

    registro = {
        'codigo': codigo.strip() if isinstance(codigo, str) else None,
        'nombre': nombre.strip() if isinstance(nombre, str) else None,
        'requisitos': requisitos_evaluados
    }
    if motivos:
        return None, {'indice': indice, **registro, 'motivos': motivos}
    return registro, None


def generar_resultados(solicitudes):
    """Clasifica una lista y devuelve categorías y resumen para la pantalla/API."""
    elegibles = []
    rechazos = []
    for indice, solicitud in enumerate(solicitudes, start=1):
        elegible, rechazo = _evaluar_solicitud(solicitud, indice)
        if rechazo:
            rechazos.append(rechazo)
        else:
            elegibles.append(elegible)

    return {
        'estado': 'ok',
        'resumen': {
            'total': len(solicitudes),
            'elegibles': len(elegibles),
            'rechazadas': len(rechazos)
        },
        'elegibilidad': elegibles,
        'rechazos': rechazos
    }
