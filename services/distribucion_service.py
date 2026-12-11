"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: distribucion_service.py
Goals........: Evaluate eligibility, calculate allocations and return rejection reasons
Professor....: Jorge Ruiz (york)
Student......: Kener Rivas Amador
================================================================================================

El cálculo recibe el padrón por JSON y devuelve asignaciones y rechazos.
"""

from datetime import date
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP


DEFAULT_PERCENTAGES = {'juntas': Decimal('50'), 'hogares': Decimal('15'), 'instituciones': Decimal('35')}
HOUSEHOLD_MAX_RATE = Decimal('3')
HOUSEHOLD_AVAILABILITY = {'Temporal': 1, 'Permanente': 2, 'Ambas': 3}
INSTITUTION_FIXED_PERCENTAGES = {
    'deportes': Decimal('5'), 'limpieza_playa': Decimal('4'), 'imas': Decimal('2'),
    'ccss': Decimal('2'), 'bomberos': Decimal('2'), 'ict': Decimal('1.5'),
    'catup': Decimal('1.5'), 'mopt': Decimal('1.5'), 'casa_cultura': Decimal('2'),
    'parque_marino': Decimal('10'), 'cruz_roja': Decimal('1'),
    'mantenimiento_vial': Decimal('10'), 'museo_maritimo': Decimal('2'),
    'biblioteca_cantonal': Decimal('1.5'),
}
CENT = Decimal('0.01')
LIQUIDATION_STATES = {'liquidada', 'cerrada', 'aprobada', 'pagada', 'ok', 'true'}


def _money(value):
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def _number(value, default=Decimal('0')):
    try:
        value = Decimal(str(value))
        return value if value.is_finite() and value >= 0 else default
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
        requisitos = []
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
        puntaje = beneficiario.get('puntaje')
        atencion = beneficiario.get('tipo_atencion')
        if type(puntaje) is not int or not 1 <= puntaje <= 5 or atencion not in tuple(HOUSEHOLD_AVAILABILITY):
            return Decimal('0')
        return Decimal('1')
    return _number(beneficiario.get('peso', beneficiario.get('porcentaje')), Decimal('1'))


def _repartir_hogares(items, fondo):
    """Aplica las reservas y los porcentajes del Excel de hogares."""
    nombres = ('puntos', 'personas', 'disponibilidad', 'igualitario')
    if not items or fondo <= 0:
        ceros = [Decimal('0.00')] * len(items)
        return ceros, {nombre: ceros[:] for nombre in nombres}

    cantidad = len(items)
    reserva = 2 * HOUSEHOLD_MAX_RATE * cantidad
    if reserva > 100:
        raise ValueError('La reserva máxima para hogares supera su fondo. Revisá los porcentajes del padrón.')

    puntos = [Decimal(item['puntaje']) / 2 + Decimal('0.5') for item in items]
    disponibilidad = [Decimal(HOUSEHOLD_AVAILABILITY[item['tipo_atencion']]) for item in items]
    poblaciones = [_number(item.get('poblacion_anual')) for item in items]
    total_personas = sum(poblaciones)
    if not total_personas:
        poblaciones = [Decimal('1')] * cantidad
        total_personas = cantidad
    personas = [poblacion * (100 - reserva) / total_personas for poblacion in poblaciones]
    remanente = (reserva - sum(puntos) - sum(disponibilidad)) / cantidad
    pesos = puntos + personas + disponibilidad + [remanente] * cantidad
    montos = _redondear_asignaciones(pesos, fondo, pesos)
    detalle = {
        nombre: montos[i * cantidad:(i + 1) * cantidad]
        for i, nombre in enumerate(nombres)
    }
    return [sum(valores) for valores in zip(*detalle.values())], detalle


def _repartir_instituciones(items, fondo):
    """Aplica cuotas fijas como porcentaje del fondo institucional y divide el remanente por igual."""
    if not items or fondo <= 0:
        ceros = [Decimal('0.00')] * len(items)
        return ceros, ceros[:], ceros[:], Decimal('0.00')
    fijas = [Decimal('0.00')] * len(items)
    por_categoria = {}
    for indice, item in enumerate(items):
        categoria = item.get('categoria_distribucion', 'otra')
        if categoria in INSTITUTION_FIXED_PERCENTAGES:
            por_categoria.setdefault(categoria, []).append(indice)
    for categoria, indices in por_categoria.items():
        cuota = (fondo * INSTITUTION_FIXED_PERCENTAGES[categoria] / 100).quantize(CENT, ROUND_DOWN)
        montos = _redondear_asignaciones(indices, cuota, [Decimal('1')] * len(indices))
        for indice, monto in zip(indices, montos):
            fijas[indice] += monto
    remanente = fondo - sum(fijas)
    extras = _redondear_asignaciones(items, remanente, [Decimal('1')] * len(items))
    totales = [base + extra for base, extra in zip(fijas, extras)]
    return totales, fijas, extras, remanente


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


def calcular_fondos_por_tipo(presupuesto, porcentajes=None):
    porcentajes = DEFAULT_PERCENTAGES if porcentajes is None else porcentajes
    montos = _redondear_asignaciones(porcentajes, presupuesto, list(porcentajes.values()))
    return dict(zip(porcentajes, montos))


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
            peso = _peso(registro, tipo)
            if tipo == 'hogares' and peso <= 0:
                motivos.append('Indicá un puntaje de 1 a 5 y un tipo de atención válido.')
            if tipo == 'instituciones' and registro.get('categoria_distribucion', 'otra') not in (
                *INSTITUTION_FIXED_PERCENTAGES, 'otra'
            ):
                motivos.append('La categoría de distribución institucional no es válida.')
            if motivos:
                rechazos.append({'tipo': tipo, 'indice': indice,
                                 'codigo': registro.get('codigo'), 'nombre': registro.get('nombre'),
                                 'motivos': motivos})
            else:
                registro['peso'] = peso
                elegibles[tipo].append(registro)
            todos.append(registro)

    asignaciones = []
    fondos = calcular_fondos_por_tipo(presupuesto, porcentajes)
    pendientes = {}
    sobrante_redistribuido = Decimal('0.00')
    for tipo, fondo in fondos.items():
        candidatos = elegibles[tipo]
        pesos = [item['peso'] for item in candidatos]
        if candidatos and sum(pesos, Decimal('0')) <= 0:
            for item in candidatos:
                rechazos.append({'tipo': tipo, 'indice': item['indice'], 'codigo': item.get('codigo'),
                                 'nombre': item.get('nombre'),
                                 'motivos': ['No tiene un peso oficial válido para distribuir los fondos.']})
            elegibles[tipo] = []
            if fondo > 0:
                pendientes[tipo] = fondo
            continue
        if not candidatos:
            if fondo > 0:
                pendientes[tipo] = fondo
            continue
        if tipo == 'hogares':
            montos, detalle = _repartir_hogares(candidatos, fondo)
        elif tipo == 'instituciones':
            montos, fijas, extras, remanente = _repartir_instituciones(candidatos, fondo)
            sobrante_redistribuido += remanente
            detalle = {'cuota_fija': fijas, 'parte_igualitaria': extras}
        else:
            montos = _redondear_asignaciones(candidatos, fondo, pesos)
            detalle = {}
        for indice, (item, monto) in enumerate(zip(candidatos, montos)):
            fila = {'tipo': tipo, 'codigo': item.get('codigo'), 'nombre': item.get('nombre'),
                    'peso': str(item['peso']), 'monto': str(monto)}
            if tipo == 'hogares':
                fila.update({'puntaje': item.get('puntaje'),
                             'personas_atendidas': item.get('poblacion_anual'),
                             'tipo_atencion': item.get('tipo_atencion')})
            if tipo in ('hogares', 'instituciones'):
                fila['detalle_componentes'] = {
                    nombre: str(valores[indice]) for nombre, valores in detalle.items()
                }
            if tipo == 'instituciones':
                fila['categoria_distribucion'] = item.get('categoria_distribucion', 'otra')
            asignaciones.append(fila)

    return {
        'estado': 'ok',
        'periodo': str(hoy),
        'presupuesto': str(_money(presupuesto)),
        'porcentajes': {tipo: str(valor) for tipo, valor in porcentajes.items()},
        'fondos_por_tipo': {tipo: str(valor) for tipo, valor in fondos.items()},
        'pendiente_por_tipo': {tipo: str(valor) for tipo, valor in pendientes.items()},
        'resumen': {'total': len(todos), 'elegibles': sum(map(len, elegibles.values())),
                    'rechazadas': len(rechazos), 'asignado': str(sum((_number(x['monto']) for x in asignaciones), Decimal('0.00'))),
                    'pendiente_asignar': str(sum(pendientes.values(), Decimal('0.00'))),
                    'sobrante_redistribuido': str(_money(sobrante_redistribuido))},
        'elegibilidad': {tipo: [item['codigo'] for item in items] for tipo, items in elegibles.items()},
        'asignaciones': asignaciones,
        'rechazos': rechazos
    }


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
