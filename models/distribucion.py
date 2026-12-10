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
        db.distribuciones.insert_one({'_id': self.clave, **self.documento})
        return True


def buscar_distribucion(tipo, codigo, anio):
    db = contextDB()
    documento = db.distribuciones.find_one({'_id': clave_documento(tipo, codigo, anio)})
    return None if documento is None else datos_json(documento)


def listar_distribuciones(anio):
    db = contextDB()
    resultados = db.distribuciones.find({'anio': anio}).sort([
        ('tipo_beneficiario', 1), ('codigo_beneficiario', 1)
    ])
    return [datos_json(resultado) for resultado in resultados]
