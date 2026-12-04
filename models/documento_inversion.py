import re
from datetime import date
from decimal import Decimal

from bson.decimal128 import Decimal128



COLECCIONES = {'junta': 'juntas', 'institucion': 'instituciones', 'hogar': 'hogares'}


def texto(datos, campo):
    valor = datos.get(campo)
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f'El campo {campo} requiere texto.')
    return valor.strip()


def monto(datos, campo, admite_negativo=False):
    valor = datos.get(campo)
    if not isinstance(valor, str) or not re.fullmatch(r'-?[0-9]{1,32}(?:\.[0-9]{1,2})?', valor):
        raise ValueError(f'Enviá {campo} como texto con punto y hasta dos decimales.')
    decimal = Decimal(valor)
    if decimal < 0 and not admite_negativo:
        raise ValueError(f'El campo {campo} no puede ser negativo.')
    return Decimal128(f'{decimal:.2f}')


def clave_documento(tipo, codigo, anio):
    return {'tipo_beneficiario': tipo, 'codigo_beneficiario': codigo, 'anio': anio}


def datos_json(documento):
    # MongoDB guarda los montos como Decimal128. El JSON los devuelve como texto.
    return {
        campo: str(valor) if isinstance(valor, Decimal128) else valor
        for campo, valor in documento.items() if campo != '_id'
    }


class DocumentoInversion:
    def __init__(self, datos):
        if not isinstance(datos, dict):
            raise ValueError('Enviá el documento como JSON.')

        tipo = texto(datos, 'tipo_beneficiario')
        if tipo not in COLECCIONES:
            raise ValueError('El tipo de beneficiario debe ser junta, institucion u hogar.')
        codigo = texto(datos, 'codigo_beneficiario')
        anio = datos.get('anio')
        if type(anio) is not int or not 1000 <= anio <= 9999:
            raise ValueError('El año debe ser un entero de cuatro dígitos.')

        entrega = texto(datos, 'fecha_entrega')
        try:
            fecha = date.fromisoformat(entrega)
        except ValueError:
            raise ValueError('Usá una fecha de entrega válida en formato AAAA-MM-DD.') from None
        if fecha.isoformat() != entrega:
            raise ValueError('Usá AAAA-MM-DD para la fecha de entrega.')

        self.clave = clave_documento(tipo, codigo, anio)
        self.documento = {
            **self.clave,
            'periodo': texto(datos, 'periodo'),
            'fecha_entrega': entrega,
            'descripcion': texto(datos, 'descripcion')
        }

    def guardar(self):
        from database.conexion import contextDB
        db = contextDB()
        coleccion = COLECCIONES[self.clave['tipo_beneficiario']]
        codigo = self.clave['codigo_beneficiario']
        if db[coleccion].find_one({'_id': codigo}, {'_id': 1}) is None:
            return False
        db[self.coleccion].insert_one({'_id': self.clave, **self.documento})
        return True

    @classmethod
    def buscar(cls, tipo, codigo, anio):
        from database.conexion import contextDB
        db = contextDB()
        documento = db[cls.coleccion].find_one({'_id': clave_documento(tipo, codigo, anio)})
        if documento is None:
            return None
        datos = datos_json(documento)
        datos['detalle'] = [datos_json(linea) for linea in documento['detalle']]
        return datos

    @staticmethod
    def leer_detalle(datos):
        detalle = datos.get('detalle')
        if not isinstance(detalle, list) or not detalle:
            raise ValueError('Enviá al menos una línea en detalle.')
        for linea in detalle:
            if not isinstance(linea, dict):
                raise ValueError('Cada línea del detalle debe ser un objeto JSON.')
        return detalle
