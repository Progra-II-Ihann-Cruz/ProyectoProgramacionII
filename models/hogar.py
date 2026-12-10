"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: hogar.py
Goals........: Model and store beneficiary care homes
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from database.conexion import contextDB
from models.beneficiario import Beneficiario


class Hogar(Beneficiario):
    def __init__(self, nombre, personeria, vencimiento, distrito, ubicacion,
                 telefonos, correos, cuentas, presidente, tesorero,
                 tipo_poblacion, tipo_atencion, puntaje, horario_atencion,
                 poblacion_anual):
        super().__init__(personeria, nombre, personeria, vencimiento,
                         distrito, ubicacion, telefonos, correos, cuentas)
        self.presidente = presidente
        self.tesorero = tesorero
        self.tipo_poblacion = tipo_poblacion
        self.tipo_atencion = tipo_atencion
        self.puntaje = puntaje
        self.horario_atencion = horario_atencion
        self.poblacion_anual = poblacion_anual

    def datos_hogar(self):
        return {
            'codigo': self.codigo,
            'nombre': self.nombre,
            'personeria': self.personeria,
            'vencimiento': self.vencimiento,
            'distrito': self.distrito,
            'ubicacion': self.ubicacion,
            'telefonos': self.telefonos,
            'correos': self.correos,
            'cuentas': self.cuentas,
            'presidente': self.presidente,
            'tesorero': self.tesorero,
            'tipo_poblacion': self.tipo_poblacion,
            'tipo_atencion': self.tipo_atencion,
            'puntaje': self.puntaje,
            'horario_atencion': self.horario_atencion,
            'poblacion_anual': self.poblacion_anual
        }

    def guardar(self):
        db = contextDB()
        datos = self.datos_hogar()
        datos['_id'] = self.codigo
        db.hogares.insert_one(datos)

    def actualizar(self):
        db = contextDB()
        resultado = db.hogares.update_one(
            {'_id': self.codigo},
            {'$set': self.datos_hogar()}
        )
        return resultado.matched_count == 1


def buscar_hogar(codigo):
    db = contextDB()
    return db.hogares.find_one({'_id': codigo}, {'_id': 0})


def listar_hogares():
    db = contextDB()
    hogares = db.hogares.find({}, {
        '_id': 0,
        'codigo': 1,
        'nombre': 1,
        'distrito': 1
    }).sort('codigo', 1)
    return list(hogares)
