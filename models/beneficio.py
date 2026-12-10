"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: beneficio.py
Goals........: Validate and store annual benefits in MongoDB
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

import re
from decimal import Decimal

from bson.decimal128 import Decimal128

from database.conexion import contextDB


class Beneficio:
    def __init__(self, anio, monto):
        if type(anio) is not int or not 1000 <= anio <= 9999:
            raise ValueError('El año debe ser un entero de cuatro dígitos.')

        if not isinstance(monto, str) or not re.fullmatch(r'[0-9]{1,32}(?:\.[0-9]{1,2})?', monto):
            raise ValueError('Enviá el monto como texto, con punto y hasta dos decimales.')

        valor = Decimal(monto)
        if valor <= 0:
            raise ValueError('El monto debe ser mayor que cero.')

        self.anio = anio
        self.monto = Decimal128(f'{valor:.2f}')

    def guardar(self):
        db = contextDB()
        db.beneficios.insert_one({
            '_id': self.anio,
            'anio': self.anio,
            'monto': self.monto
        })

    def actualizar(self):
        db = contextDB()
        resultado = db.beneficios.update_one(
            {'_id': self.anio},
            {'$set': {'monto': self.monto}}
        )
        return resultado.matched_count == 1


def beneficio_json(documento):
    return {
        'anio': documento['anio'],
        'monto': str(documento['monto'])
    }


def buscar_beneficio(anio):
    db = contextDB()
    documento = db.beneficios.find_one({'_id': anio}, {'_id': 0})
    if documento is None:
        return None
    return beneficio_json(documento)


def listar_beneficios():
    db = contextDB()
    documentos = db.beneficios.find({}, {'_id': 0}).sort('anio', 1)
    return [beneficio_json(documento) for documento in documentos]
