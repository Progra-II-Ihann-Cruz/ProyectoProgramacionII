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
    clave_documento, datos_json, existe_beneficiario, leer_clave_documento, monto
)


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
        if self.clave['tipo_beneficiario'] == 'junta' and db.distribuciones_juntas.find_one(
            {'_id': self.clave['anio']}, {'_id': 1}
        ) is not None:
            raise DuplicateKeyError('El año tiene un reparto de juntas calculado.')
        db.distribuciones.insert_one({'_id': self.clave, **self.documento})
        return True


def buscar_distribucion(tipo, codigo, anio):
    db = contextDB()
    if tipo == 'junta':
        guardada = db.distribuciones_juntas.find_one({'_id': anio}, {'resultados': 1})
        if guardada is not None:
            resultado = next((fila for fila in guardada['resultados']
                              if fila['codigo_beneficiario'] == codigo), None)
            return None if resultado is None else datos_json(resultado)
    documento = db.distribuciones.find_one({'_id': clave_documento(tipo, codigo, anio)})
    return None if documento is None else datos_json(documento)


def listar_distribuciones(anio):
    db = contextDB()
    guardada = db.distribuciones_juntas.find_one({'_id': anio}, {'resultados': 1})
    resultados = [
        datos_json(fila) for fila in db.distribuciones.find({'anio': anio})
        if guardada is None or fila['tipo_beneficiario'] != 'junta'
    ]
    if guardada is not None:
        resultados.extend(datos_json(fila) for fila in guardada['resultados'])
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

    db = contextDB()
    if db.distribuciones.find_one({'anio': anio, 'tipo_beneficiario': 'junta'}, {'_id': 1}) is not None:
        return False

    # Una escritura guarda el resultado completo del año en MongoDB.
    db.distribuciones_juntas.replace_one({'_id': anio}, {
        '_id': anio,
        'anio': anio,
        'fecha_evaluacion': calculo['fecha_evaluacion'],
        'fondo_juntas': monto(calculo, 'fondo_juntas'),
        'resumen': calculo['resumen'],
        'resultados': resultados,
    }, upsert=True)
    return True


def leer_datos_juntas_distribucion(anio):
    db = contextDB()
    juntas = list(db.juntas.find({}, {
        '_id': 0, 'codigo': 1, 'nombre': 1, 'vencimiento': 1, 'cantidad_alumnos': 1
    }).sort('codigo', 1))
    planes = {
        plan['codigo_beneficiario']: plan
        for plan in db.planes_inversion.find(
            {'tipo_beneficiario': 'junta', 'anio': anio},
            {'_id': 0, 'codigo_beneficiario': 1, 'fecha_entrega': 1, 'monto_solicitado': 1},
        )
    }
    liquidaciones = {
        liquidacion['codigo_beneficiario']: liquidacion
        for liquidacion in db.liquidaciones.find(
            {'tipo_beneficiario': 'junta', 'anio': anio - 1},
            {'_id': 0, 'codigo_beneficiario': 1, 'fecha_entrega': 1},
        )
    }
    return juntas, planes, liquidaciones
