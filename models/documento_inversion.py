"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: documento_inversion.py
Goals........: Share document validation, deadline checks and MongoDB access
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales; Jefferson Ortega Gómez
================================================================================================"""

import re
from datetime import date
from decimal import Decimal

from bson.decimal128 import Decimal128


COLECCIONES = {
    "junta": "juntas",
    "institucion": "instituciones",
    "hogar": "hogares",
}


def texto(datos, campo):
    valor = datos.get(campo)
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"El campo {campo} requiere texto.")
    return valor.strip()


def monto(datos, campo, admite_negativo=False):
    valor = datos.get(campo)
    if not isinstance(valor, str) or not re.fullmatch(
        r"-?[0-9]{1,32}(?:\.[0-9]{1,2})?", valor
    ):
        raise ValueError(f"Enviá {campo} como texto con punto y hasta dos decimales.")

    decimal = Decimal(valor)
    if decimal < 0 and not admite_negativo:
        raise ValueError(f"El campo {campo} no puede ser negativo.")

    return Decimal128(f"{decimal:.2f}")


def clave_documento(tipo, codigo, anio):
    return {
        "tipo_beneficiario": tipo,
        "codigo_beneficiario": codigo,
        "anio": anio,
    }


def leer_clave_documento(datos):
    tipo = texto(datos, "tipo_beneficiario")
    if tipo not in COLECCIONES:
        raise ValueError("El tipo de beneficiario debe ser junta, institucion u hogar.")

    codigo = texto(datos, "codigo_beneficiario")
    anio = datos.get("anio")
    if type(anio) is not int or not 1000 <= anio <= 9999:
        raise ValueError("El año debe ser un entero de cuatro dígitos.")

    return clave_documento(tipo, codigo, anio)


def existe_beneficiario(db, clave):
    coleccion = COLECCIONES[clave["tipo_beneficiario"]]
    filtro = {"_id": clave["codigo_beneficiario"]}
    return db[coleccion].find_one(filtro, {"_id": 1}) is not None


def datos_json(documento):
    return {
        campo: str(valor) if isinstance(valor, Decimal128) else valor
        for campo, valor in documento.items()
        if campo != "_id"
    }


class DocumentoInversion:
    def __init__(self, datos):
        if not isinstance(datos, dict):
            raise ValueError("Enviá el documento como JSON.")

        self.clave = leer_clave_documento(datos)
        entrega = texto(datos, "fecha_entrega")
        try:
            fecha = date.fromisoformat(entrega)
        except ValueError:
            raise ValueError(
                "Usá una fecha de entrega válida en formato AAAA-MM-DD."
            ) from None

        if fecha.isoformat() != entrega:
            raise ValueError("Usá AAAA-MM-DD para la fecha de entrega.")

        self.documento = {
            **self.clave,
            "periodo": texto(datos, "periodo"),
            "fecha_entrega": entrega,
            "descripcion": texto(datos, "descripcion"),
        }

    def guardar(self):
        from database.conexion import contextDB

        db = contextDB()
        if not existe_beneficiario(db, self.clave):
            return False

        self.estado_plazo = self.clasificar_plazo(
            db, self.clave["anio"], self.documento["fecha_entrega"]
        )
        db[self.coleccion].insert_one({"_id": self.clave, **self.documento})
        return True

    @classmethod
    def buscar(cls, tipo, codigo, anio):
        from database.conexion import contextDB

        db = contextDB()
        documento = db[cls.coleccion].find_one(
            {"_id": clave_documento(tipo, codigo, anio)}
        )
        if documento is None:
            return None

        datos = datos_json(documento)
        datos["detalle"] = [datos_json(linea) for linea in documento["detalle"]]
        datos["estado_plazo"] = cls.clasificar_plazo(
            db, anio, documento["fecha_entrega"]
        )
        return datos

    @classmethod
    def clasificar_plazo(cls, db, anio, fecha_entrega):
        inicio, fin = cls.campos_plazo
        parametros = db.parametros.find_one({"_id": anio}, {inicio: 1, fin: 1})

        if parametros is None:
            return "sin_parametros"

        if parametros[inicio] <= fecha_entrega <= parametros[fin]:
            return "en_plazo"

        return "fuera_de_plazo"

    @staticmethod
    def leer_detalle(datos):
        detalle = datos.get("detalle")
        if not isinstance(detalle, list) or not detalle:
            raise ValueError("Enviá al menos una línea en detalle.")

        for linea in detalle:
            if not isinstance(linea, dict):
                raise ValueError("Cada línea del detalle debe ser un objeto JSON.")

        return detalle