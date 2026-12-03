from flask import Blueprint, abort, jsonify, request
from pymongo.errors import DuplicateKeyError, PyMongoError

from models.registros_maestros import (
    consultar,
    crear,
    eliminar,
    modificar,
    validar_registro,
)


datos_maestros = Blueprint("datos_maestros", __name__)

CLAVES = {
    "instituciones": "codigo",
    "hogares": "codigo",
    "parametros": "anio",
    "beneficios": "anio",
}


def leer_registro(tipo):
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        raise ValueError("Enviá un objeto JSON con los datos del formulario.")
    return validar_registro(tipo, datos)


@datos_maestros.post("/api/<tipo>")
def registrar(tipo):
    if tipo not in CLAVES:
        abort(404)

    try:
        datos = leer_registro(tipo)
        clave = str(datos[CLAVES[tipo]])
        crear(tipo, clave, datos)
    except ValueError as error:
        return jsonify(mensaje=str(error)), 400
    except DuplicateKeyError:
        return jsonify(mensaje="Ya existe un registro con ese identificador."), 409
    except PyMongoError:
        abort(503)

    return jsonify(datos), 201


@datos_maestros.route("/api/<tipo>/<string:clave>", methods=["GET", "PUT", "DELETE"])
def registro(tipo, clave):
    if tipo not in CLAVES:
        abort(404)

    try:
        if request.method in ("GET", "HEAD"):
            datos = consultar(tipo, clave)
            if datos is not None:
                return jsonify(datos)

        elif request.method == "PUT":
            datos = leer_registro(tipo)
            if str(datos[CLAVES[tipo]]) != clave:
                return jsonify(
                    mensaje="El identificador debe coincidir con el de la consulta."
                ), 400

            if modificar(tipo, clave, datos):
                return jsonify(datos)

        elif request.method == "DELETE" and eliminar(tipo, clave):
            return "", 204

    except ValueError as error:
        return jsonify(mensaje=str(error)), 400
    except PyMongoError:
        abort(503)

    return jsonify(mensaje="No se encontró ese registro."), 404