"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: junta.py
Goals........: Model and store beneficiary school boards and enrollment data
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from database.conexion import contextDB
from models.beneficiario import Beneficiario


class Junta(Beneficiario):
    def __init__(self, codigo, nombre, personeria, vencimiento,
                 distrito, ubicacion, telefonos, correos, cuentas,
                 director, anio_matricula, cantidad_alumnos):
        super().__init__(codigo, nombre, personeria, vencimiento,
                         distrito, ubicacion, telefonos, correos, cuentas)
        self.director = director
        self.anio_matricula = anio_matricula
        self.cantidad_alumnos = cantidad_alumnos

    def datos_junta(self):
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
            'director': self.director,
            'anio_matricula': self.anio_matricula,
            'cantidad_alumnos': self.cantidad_alumnos
        }

    def guardar(self):
        db = contextDB()
        datos = self.datos_junta()
        datos['_id'] = self.codigo
        db.juntas.insert_one(datos)

    def actualizar(self):
        db = contextDB()
        resultado = db.juntas.update_one(
            {'_id': self.codigo},
            {'$set': self.datos_junta()}
        )
        return resultado.matched_count == 1


def buscar_junta(codigo):
    db = contextDB()
    return db.juntas.find_one({'_id': codigo}, {'_id': 0})


def listar_juntas():
    db = contextDB()
    juntas = db.juntas.find({}, {
        '_id': 0,
        'codigo': 1,
        'nombre': 1,
        'distrito': 1
    }).sort('codigo', 1)
    return list(juntas)
