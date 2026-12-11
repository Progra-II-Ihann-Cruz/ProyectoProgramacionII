"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: distribucion.py
Goals........: Validate, store and query distribution results
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from pymongo.errors import DuplicateKeyError

from database.conexion import contextDB
from models.documento_inversion import (
    COLECCIONES, clave_documento, datos_json, existe_beneficiario, leer_clave_documento, monto
)

COLECCIONES_REPARTO = {
    'junta': 'distribuciones_juntas',
    'hogar': 'distribuciones_hogares',
    'institucion': 'distribuciones_instituciones',
}

CAMPOS_BENEFICIARIO = {
    'junta': ('anio_matricula', 'cantidad_alumnos'),
    'hogar': ('tipo_poblacion', 'tipo_atencion', 'puntaje', 'horario_atencion', 'poblacion_anual'),
    'institucion': ('descripcion_funciones', 'categoria_distribucion'),
}


class Distribucion:
    def __init__(self, datos):
        if not isinstance(datos, dict):
            raise ValueError('Enviá el resultado de distribución como JSON.')

        self.clave = leer_clave_documento(datos)
        elegible = datos.get('elegible')
        if type(elegible) is not bool:
            raise ValueError('El campo elegible debe ser true o false.')

        motivos = datos.get('motivos_rechazo', [])
        if not isinstance(motivos, list) or any(
            not isinstance(motivo, str) or not motivo.strip() for motivo in motivos
        ):
            raise ValueError('El campo motivos_rechazo debe ser una lista de textos.')
        if elegible and motivos:
            raise ValueError('Un resultado elegible no debe incluir motivos de rechazo.')
        if not elegible and not motivos:
            raise ValueError('Indicá al menos un motivo de rechazo.')

        otorgado = monto(datos, 'monto_otorgado')
        if not elegible and otorgado.to_decimal() != 0:
            raise ValueError('El monto otorgado debe ser cero si hubo rechazo.')

        solicitado = None
        if elegible or datos.get('monto_solicitado') is not None:
            solicitado = monto(datos, 'monto_solicitado')

        self.documento = {
            **self.clave,
            'elegible': elegible,
            'monto_solicitado': solicitado,
            'monto_otorgado': otorgado,
            'motivos_rechazo': [motivo.strip() for motivo in motivos]
        }

    def guardar(self):
        db = contextDB()
        if not existe_beneficiario(db, self.clave):
            return False
        tipo = self.clave['tipo_beneficiario']
        if db[COLECCIONES_REPARTO[tipo]].find_one(
            {'_id': self.clave['anio']}, {'_id': 1}
        ) is not None:
            raise DuplicateKeyError('El año tiene un reparto guardado para esta categoría.')
        db.distribuciones.insert_one({'_id': self.clave, **self.documento})
        return True


def buscar_distribucion(tipo, codigo, anio):
    db = contextDB()
    guardada = db[COLECCIONES_REPARTO[tipo]].find_one({'_id': anio}, {'resultados': 1})
    if guardada is not None:
        resultado = next((fila for fila in guardada['resultados']
                          if fila['codigo_beneficiario'] == codigo), None)
        return None if resultado is None else datos_json(resultado)
    documento = db.distribuciones.find_one({'_id': clave_documento(tipo, codigo, anio)})
    return None if documento is None else datos_json(documento)


def listar_distribuciones(anio):
    db = contextDB()
    lotes = {}
    for tipo, coleccion in COLECCIONES_REPARTO.items():
        guardada = db[coleccion].find_one({'_id': anio}, {'resultados': 1})
        if guardada is not None:
            lotes[tipo] = guardada['resultados']
    resultados = [
        datos_json(fila) for fila in db.distribuciones.find({'anio': anio})
        if fila['tipo_beneficiario'] not in lotes
    ]
    resultados.extend(datos_json(fila) for filas in lotes.values() for fila in filas)
    return sorted(resultados, key=lambda fila: (fila['tipo_beneficiario'], fila['codigo_beneficiario']))


def guardar_distribucion_juntas(calculo):
    anio = calculo['anio']
    resultados = []
    for registro, elegible in (
        [(fila, True) for fila in calculo['asignaciones']]
        + [(fila, False) for fila in calculo['rechazos']]
    ):
        resultado = Distribucion({
            'tipo_beneficiario': 'junta',
            'codigo_beneficiario': registro['codigo'],
            'anio': anio,
            'elegible': elegible,
            'monto_solicitado': registro['monto_solicitado'],
            'monto_otorgado': registro['monto'] if elegible else '0.00',
            'motivos_rechazo': [] if elegible else registro['motivos'],
        })
        resultados.append(resultado.documento)

    return guardar_lote_distribucion(contextDB(), 'junta', anio, resultados, {
        'fecha_evaluacion': calculo['fecha_evaluacion'],
        'fondo_juntas': monto(calculo, 'fondo_juntas'),
        'resumen': calculo['resumen'],
    })


def guardar_distribucion_categoria(calculo):
    tipo = calculo['tipo_beneficiario']
    anio = calculo['anio']
    resultados = []
    for registro, elegible in (
        [(fila, True) for fila in calculo['asignaciones']]
        + [(fila, False) for fila in calculo['rechazos']]
    ):
        resultado = Distribucion({
            'tipo_beneficiario': tipo,
            'codigo_beneficiario': registro['codigo'],
            'anio': anio,
            'elegible': elegible,
            'monto_solicitado': registro.get('monto_solicitado'),
            'monto_otorgado': registro['monto'] if elegible else '0.00',
            'motivos_rechazo': [] if elegible else registro['motivos'],
        })
        resultados.append(resultado.documento)
    return guardar_lote_distribucion(contextDB(), tipo, anio, resultados, {
        'fondo_categoria': monto(calculo, 'fondo_categoria'),
        'resumen': calculo['resumen'],
    })


def guardar_lote_distribucion(db, tipo, anio, resultados, metadatos=None):
    if db.distribuciones.find_one({'anio': anio, 'tipo_beneficiario': tipo}, {'_id': 1}) is not None:
        return False
    # Una escritura guarda la categoría completa para el año indicado.
    db[COLECCIONES_REPARTO[tipo]].replace_one({'_id': anio}, {
        '_id': anio,
        'anio': anio,
        'resultados': resultados,
        **(metadatos or {}),
    }, upsert=True)
    return True


def guardar_resultados_por_categoria(tipo, anio, resultados):
    if not isinstance(resultados, list) or not resultados or any(
        not isinstance(fila, dict) for fila in resultados
    ):
        raise ValueError('Enviá una lista no vacía de resultados como objetos JSON.')
    if any(fila.get('tipo_beneficiario', tipo) != tipo or fila.get('anio', anio) != anio
           for fila in resultados):
        raise ValueError('El tipo de beneficiario y el año deben coincidir con la URL.')
    filas = [
        Distribucion({**fila, 'tipo_beneficiario': tipo, 'anio': anio}).documento
        for fila in resultados
    ]
    codigos = [fila['codigo_beneficiario'] for fila in filas]
    if len(set(codigos)) != len(codigos):
        raise ValueError('Cada beneficiario puede aparecer una sola vez en el reparto.')

    db = contextDB()
    existentes = db[COLECCIONES[tipo]].distinct('_id', {'_id': {'$in': codigos}})
    if len(existentes) != len(codigos):
        return None
    return guardar_lote_distribucion(db, tipo, anio, filas)


def leer_datos_distribucion(tipo, anio):
    db = contextDB()
    proyeccion = dict.fromkeys(
        ('codigo', 'nombre', 'vencimiento', 'distrito', *CAMPOS_BENEFICIARIO[tipo]), 1
    )
    beneficiarios = list(db[COLECCIONES[tipo]].find({}, {'_id': 0, **proyeccion}).sort('codigo', 1))
    planes = {
        plan['codigo_beneficiario']: plan
        for plan in db.planes_inversion.find(
            {'tipo_beneficiario': tipo, 'anio': anio},
            {'_id': 0, 'codigo_beneficiario': 1, 'fecha_entrega': 1, 'monto_solicitado': 1},
        )
    }
    liquidaciones = {
        liquidacion['codigo_beneficiario']: liquidacion
        for liquidacion in db.liquidaciones.find(
            {'tipo_beneficiario': tipo, 'anio': anio - 1},
            {'_id': 0, 'codigo_beneficiario': 1, 'fecha_entrega': 1,
             'monto_otorgado': 1, 'monto_aplicado': 1, 'saldo_sin_usar': 1},
        )
    }
    return beneficiarios, planes, liquidaciones
