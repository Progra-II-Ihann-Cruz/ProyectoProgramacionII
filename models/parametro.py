"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: parametro.py
Goals........: Validate and store submission deadlines by budget year
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from datetime import date

from database.conexion import contextDB


class Parametro:
    def __init__(self, anio, inicio_plan, fin_plan,
                 inicio_liquidacion, fin_liquidacion):
        if type(anio) is not int or not 1000 <= anio <= 9999:
            raise ValueError('El año debe ser un entero de cuatro dígitos.')

        self.validar_periodo(inicio_plan, fin_plan, 'planes de inversión')
        self.validar_periodo(inicio_liquidacion, fin_liquidacion, 'liquidaciones')

        self.anio = anio
        self.inicio_plan = inicio_plan
        self.fin_plan = fin_plan
        self.inicio_liquidacion = inicio_liquidacion
        self.fin_liquidacion = fin_liquidacion

    @staticmethod
    def validar_periodo(inicio, fin, documento):
        try:
            fecha_inicio = date.fromisoformat(inicio)
            fecha_fin = date.fromisoformat(fin)
        except (TypeError, ValueError):
            raise ValueError(f'Usá fechas válidas en formato AAAA-MM-DD para {documento}.') from None

        if fecha_inicio.isoformat() != inicio or fecha_fin.isoformat() != fin:
            raise ValueError(f'Usá fechas en formato AAAA-MM-DD para {documento}.')

        if fecha_inicio > fecha_fin:
            raise ValueError(f'La fecha de inicio debe ser anterior o igual a la de cierre para {documento}.')

    def datos_parametro(self):
        return {
            'anio': self.anio,
            'inicio_plan': self.inicio_plan,
            'fin_plan': self.fin_plan,
            'inicio_liquidacion': self.inicio_liquidacion,
            'fin_liquidacion': self.fin_liquidacion
        }

    def guardar(self):
        db = contextDB()
        datos = self.datos_parametro()
        datos['_id'] = self.anio
        db.parametros.insert_one(datos)

    def actualizar(self):
        db = contextDB()
        resultado = db.parametros.update_one(
            {'_id': self.anio},
            {'$set': self.datos_parametro()}
        )
        return resultado.matched_count == 1


def buscar_parametro(anio):
    db = contextDB()
    return db.parametros.find_one({'_id': anio}, {'_id': 0})


def listar_parametros():
    db = contextDB()
    return list(db.parametros.find({}, {'_id': 0}).sort('anio', 1))
