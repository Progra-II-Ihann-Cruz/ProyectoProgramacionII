"""Reglas de elegibilidad y distribución de fondos.

El cálculo es deliberadamente determinista y no depende de MongoDB. La API
recibe el padrón ya cargado y devuelve tanto los rechazos como el detalle de
cada asignación. Los pesos que provienen del Excel oficial deben enviarse como
``peso_excel`` (o ``monto_excel`` cuando el Excel ya trae el monto calculado).
"""

from datetime import date
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP


DEFAULT_PERCENTAGES = {'juntas': Decimal('50'), 'hogares': Decimal('15'), 'instituciones': Decimal('35')}
CENT = Decimal('0.01')
LIQUIDATION_STATES = {'liquidada', 'cerrada', 'aprobada', 'pagada', 'ok', 'true'}


def _money(value):
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def _number(value, default=Decimal('0')):
    try:
        value = Decimal(str(value))
        return value if value >= 0 else default
    except (ArithmeticError, TypeError, ValueError):
        return default


def _date(value):
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
    return None


def _motivos_basicos(beneficiario, hoy):
    motivos = []
    if not isinstance(beneficiario, dict):
        return ['El beneficiario debe ser un objeto JSON.']
    if not isinstance(beneficiario.get('codigo'), str) or not beneficiario['codigo'].strip():
        motivos.append('Falta un código válido.')
    if not isinstance(beneficiario.get('nombre'), str) or not beneficiario['nombre'].strip():
        motivos.append('Falta un nombre válido.')

    for campo, mensaje in (
            ('vencimiento', 'La personería o inscripción está vencida.'),
            ('fecha_limite', 'Incumple el plazo de la convocatoria.'),
            ('plazo', 'Incumple el plazo establecido.'),
            ('fecha_vencimiento', 'El plazo del beneficio está vencido.')):
        valor = beneficiario.get(campo)
        fecha = _date(valor)
        if valor is not None and fecha is None:
            motivos.append(f'El campo {campo} debe usar el formato AAAA-MM-DD.')
        elif fecha and fecha < hoy:
            motivos.append(mensaje)

    entrega = _date(beneficiario.get('fecha_entrega'))
    limite = _date(beneficiario.get('fecha_limite'))
    if beneficiario.get('fecha_entrega') is not None and entrega is None:
        motivos.append('La fecha_entrega debe usar el formato AAAA-MM-DD.')
    if entrega and limite and entrega > limite:
        motivos.append('La entrega fue registrada después del plazo.')

    requisitos = beneficiario.get('requisitos', [])
    if requisitos is not None and not isinstance(requisitos, list):
        motivos.append('Los requisitos deben ser una lista.')
    for requisito in requisitos or []:
        if not isinstance(requisito, dict):
            motivos.append('Cada requisito debe ser un objeto.')
        elif requisito.get('cumple') is not True:
            nombre = requisito.get('nombre', 'sin nombre')
            motivos.append(f'No cumple el requisito: {nombre}.')

    liquidacion = beneficiario.get('liquidacion_anterior')
    liquidada = beneficiario.get('periodo_anterior_liquidado')
    if liquidada is not True:
        liquidada = isinstance(liquidacion, dict) and (
            liquidacion.get('liquidada') is True
            or str(liquidacion.get('estado', '')).strip().lower() in LIQUIDATION_STATES
        )
    if not liquidada and isinstance(liquidacion, dict):
        # También acepta la liquidación del Excel cuando sus totales cuadran.
        otorgado = liquidacion.get('monto_otorgado')
        aplicado = liquidacion.get('monto_aplicado')
        saldo = liquidacion.get('saldo_sin_usar')
        if otorgado is not None and aplicado is not None and saldo is not None:
            liquidada = (_number(otorgado) == _number(aplicado) + _number(saldo))
    if not liquidada:
        motivos.append('No se comprobó la liquidación del período anterior.')
    return motivos


def _peso(beneficiario, tipo):
    if tipo == 'juntas':
        return _number(beneficiario.get('cantidad_alumnos'))
    if tipo == 'hogares':
        # El Excel oficial puede aportar peso o monto. No se inventa un peso
        # socioeconómico cuando el dato oficial no está disponible.
        return _number(beneficiario.get('peso_excel', beneficiario.get('monto_excel', beneficiario.get('puntaje_excel', beneficiario.get('puntaje')))))
    # El porcentaje interno de instituciones no estaba definido. El fallback
    # explícito es reparto equitativo; puede sobrescribirse con peso o porcentaje.
    return _number(beneficiario.get('peso', beneficiario.get('porcentaje')), Decimal('1'))


def _validar_porcentajes(data):
    porcentajes = dict(DEFAULT_PERCENTAGES)
    recibidos = data.get('porcentajes')
    if recibidos is not None:
        if not isinstance(recibidos, dict):
            raise ValueError('porcentajes debe ser un objeto con juntas, hogares e instituciones.')
        for tipo in porcentajes:
            if tipo in recibidos:
                porcentajes[tipo] = _number(recibidos[tipo], Decimal('-1'))
    if any(valor < 0 for valor in porcentajes.values()) or sum(porcentajes.values()) != 100:
        raise ValueError('Los porcentajes de juntas, hogares e instituciones deben sumar 100.')
    return porcentajes


def _redondear_asignaciones(items, total, pesos):
    """Reparte centavos sin perder el total, usando el método de restos mayores."""
    total = _money(total)
    suma = sum(pesos, Decimal('0'))
    if not items or suma <= 0 or total <= 0:
        return [Decimal('0.00')] * len(items)
    exactos = [total * peso / suma for peso in pesos]
    resultados = [valor.quantize(CENT, rounding=ROUND_DOWN) for valor in exactos]
    faltan = int((total - sum(resultados, Decimal('0'))) * 100)
    orden = sorted(range(len(items)), key=lambda i: exactos[i] - resultados[i], reverse=True)
    for indice in orden[:faltan]:
        resultados[indice] += CENT
    return resultados


def calcular_distribucion(data, hoy=None):
    """Calcula elegibilidad, montos y redistribución de un período.

    Campos requeridos: ``presupuesto``, ``juntas``, ``hogares`` e
    ``instituciones``. Los tres últimos son listas de beneficiarios.
    """
    if not isinstance(data, dict):
        raise ValueError('El cuerpo debe ser un objeto JSON.')
    presupuesto = _number(data.get('presupuesto'), Decimal('-1'))
    if presupuesto < 0:
        raise ValueError('presupuesto debe ser un número no negativo.')
    porcentajes = _validar_porcentajes(data)
    hoy = _date(hoy) or _date(data.get('fecha_evaluacion')) or date.today()

    todos = []
    rechazos = []
    elegibles = {tipo: [] for tipo in porcentajes}
    for tipo in porcentajes:
        beneficiarios = data.get(tipo, [])
        if not isinstance(beneficiarios, list):
            raise ValueError(f'{tipo} debe ser una lista.')
        for indice, beneficiario in enumerate(beneficiarios, start=1):
            motivos = _motivos_basicos(beneficiario, hoy)
            registro = {'tipo': tipo, 'indice': indice, **(beneficiario if isinstance(beneficiario, dict) else {})}
            if motivos:
                rechazos.append({'tipo': tipo, 'indice': indice,
                                 'codigo': registro.get('codigo'), 'nombre': registro.get('nombre'),
                                 'motivos': motivos})
            else:
                registro['peso'] = _peso(beneficiario, tipo)
                elegibles[tipo].append(registro)
            todos.append(registro)

    asignaciones = []
    fondos = {}
    sobrantes = Decimal('0.00')
    for tipo, porcentaje in porcentajes.items():
        fondos[tipo] = _money(presupuesto * porcentaje / 100)
        candidatos = elegibles[tipo]
        pesos = [item['peso'] for item in candidatos]
        montos = _redondear_asignaciones(candidatos, fondos[tipo], pesos)
        if candidatos and sum(pesos, Decimal('0')) <= 0:
            for item in candidatos:
                rechazos.append({'tipo': tipo, 'indice': item['indice'], 'codigo': item.get('codigo'),
                                 'nombre': item.get('nombre'),
                                 'motivos': ['No tiene un peso oficial válido para distribuir los fondos.']})
            elegibles[tipo] = []
            sobrantes += fondos[tipo]
            continue
        if not candidatos:
            sobrantes += fondos[tipo]
        for item, monto in zip(candidatos, montos):
            asignaciones.append({'tipo': tipo, 'codigo': item.get('codigo'), 'nombre': item.get('nombre'),
                                 'peso': str(item['peso']), 'monto': str(monto)})

    # Regla general de redistribución: fondos sin candidatos se reparten entre
    # todos los elegibles restantes usando el mismo peso de cada categoría.
    if sobrantes and asignaciones:
        pesos = [_number(item['peso']) for item in asignaciones]
        extras = _redondear_asignaciones(asignaciones, sobrantes, pesos)
        for item, extra in zip(asignaciones, extras):
            item['monto'] = str(_money(_number(item['monto']) + extra))
    elif sobrantes:
        rechazos.append({'tipo': 'sistema', 'indice': None, 'codigo': None, 'nombre': None,
                         'motivos': ['No existen beneficiarios elegibles para redistribuir los fondos sobrantes.']})

    return {
        'estado': 'ok',
        'periodo': str(hoy),
        'presupuesto': str(_money(presupuesto)),
        'porcentajes': {tipo: str(valor) for tipo, valor in porcentajes.items()},
        'fondos_por_tipo': {tipo: str(valor) for tipo, valor in fondos.items()},
        'resumen': {'total': len(todos), 'elegibles': sum(map(len, elegibles.values())),
                    'rechazadas': len(rechazos), 'asignado': str(sum((_number(x['monto']) for x in asignaciones), Decimal('0'))),
                    'sobrante_redistribuido': str(_money(sobrantes))},
        'elegibilidad': {tipo: [item['codigo'] for item in items] for tipo, items in elegibles.items()},
        'asignaciones': asignaciones,
        'rechazos': rechazos
    }


def _evaluar_solicitud(solicitud, indice):
    """Compatibilidad con el endpoint provisional anterior."""
    if not isinstance(solicitud, dict):
        return None, {'indice': indice, 'codigo': None, 'motivos': ['La solicitud debe ser un objeto JSON.']}
    motivos = []
    codigo, nombre = solicitud.get('codigo'), solicitud.get('nombre')
    requisitos = solicitud.get('requisitos')
    if not isinstance(codigo, str) or not codigo.strip(): motivos.append('Falta un código de solicitud válido.')
    if not isinstance(nombre, str) or not nombre.strip(): motivos.append('Falta el nombre de la persona u organización solicitante.')
    if not isinstance(requisitos, list) or not requisitos: motivos.append('Debe incluirse al menos un requisito para evaluar.')
    evaluados = []
    for requisito in requisitos if isinstance(requisitos, list) else []:
        if not isinstance(requisito, dict) or not isinstance(requisito.get('nombre'), str) or type(requisito.get('cumple')) is not bool:
            motivos.append('Cada requisito debe tener nombre y cumple booleano.'); continue
        evaluados.append({'nombre': requisito['nombre'].strip(), 'cumple': requisito['cumple']})
        if not requisito['cumple']: motivos.append(f"No cumple el requisito: {requisito['nombre'].strip()}.")
    registro = {'codigo': codigo.strip() if isinstance(codigo, str) else None, 'nombre': nombre.strip() if isinstance(nombre, str) else None, 'requisitos': evaluados}
    return (registro, None) if not motivos else (None, {'indice': indice, **registro, 'motivos': motivos})


def generar_resultados(solicitudes):
    elegibles, rechazos = [], []
    for indice, solicitud in enumerate(solicitudes, start=1):
        elegible, rechazo = _evaluar_solicitud(solicitud, indice)
        (elegibles if elegible else rechazos).append(elegible or rechazo)
    return {'estado': 'ok', 'resumen': {'total': len(solicitudes), 'elegibles': len(elegibles), 'rechazadas': len(rechazos)},
            'elegibilidad': elegibles, 'rechazos': rechazos}
