"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: institucion.py
Goals........: Model and store beneficiary institutions
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from database.conexion import contextDB
from models.beneficiario import Beneficiario


class Institucion(Beneficiario):
    def __init__(self, nombre, personeria, vencimiento, distrito, ubicacion,
                 telefonos, correos, cuentas, descripcion_funciones,
                 presidente, tesorero, categoria_distribucion='otra'):
        # El formulario identifica a la institución por su personería.
        super().__init__(personeria, nombre, personeria, vencimiento,
                         distrito, ubicacion, telefonos, correos, cuentas)
        self.descripcion_funciones = descripcion_funciones
        self.presidente = presidente
        self.tesorero = tesorero
        self.categoria_distribucion = categoria_distribucion

    def datos_institucion(self):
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
            'descripcion_funciones': self.descripcion_funciones,
            'categoria_distribucion': self.categoria_distribucion,
            'presidente': self.presidente,
            'tesorero': self.tesorero
        }

    def guardar(self):
        db = contextDB()
        datos = self.datos_institucion()
        datos['_id'] = self.codigo
        db.instituciones.insert_one(datos)

    def actualizar(self, conservar_categoria=False):
        db = contextDB()
        datos = self.datos_institucion()
        if conservar_categoria:
            del datos['categoria_distribucion']
        resultado = db.instituciones.update_one(
            {'_id': self.codigo},
            {'$set': datos}
        )
        return resultado.matched_count == 1


def buscar_institucion(codigo):
    db = contextDB()
    datos = db.instituciones.find_one({'_id': codigo}, {'_id': 0})
    if datos is not None:
        datos.setdefault('categoria_distribucion', 'otra')
    return datos


def listar_instituciones():
    db = contextDB()
    instituciones = db.instituciones.find({}, {
        '_id': 0,
        'codigo': 1,
        'nombre': 1,
        'distrito': 1
    }).sort('codigo', 1)
    return list(instituciones)
