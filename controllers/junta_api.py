from flask import abort, jsonify, request
from pymongo.errors import DuplicateKeyError, PyMongoError

from models.junta import Junta, buscar_junta, listar_juntas
from models.registros_maestros import (
    eliminar,
    entero,
    modificar,
    texto,
    validar_beneficiario,
)


def validar_junta():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        raise ValueError("Enviá los datos de la junta como JSON.")

    registro = validar_beneficiario(datos)
    registro["director"] = texto(datos.get("director"), "el nombre del director")
    registro["anio_matricula"] = entero(
        datos.get("anio_matricula"), "año de matrícula", 1000, 9999
    )
    registro["cantidad_alumnos"] = entero(
        datos.get("cantidad_alumnos"), "cantidad de alumnos"
    )
    return registro


def registrar_junta():
    try:
        junta = Junta(**validar_junta())
        junta.guardar()
    except ValueError as error:
        return jsonify(mensaje=str(error)), 400
    except DuplicateKeyError:
        return jsonify(mensaje="Ya existe una junta con ese código."), 409
    except PyMongoError:
        abort(503)

    return jsonify(mensaje="Junta registrada.", codigo=junta.codigo), 201


def consultar_junta(codigo):
    try:
        junta = buscar_junta(codigo)
    except PyMongoError:
        abort(503)

    if junta is None:
        return jsonify(mensaje="No se encontró una junta con ese código."), 404

    return jsonify(junta)


def consultar_juntas():
    try:
        juntas = listar_juntas()
    except PyMongoError:
        abort(503)

    return jsonify(juntas)


def modificar_junta(codigo):
    try:
        registro = validar_junta()

        if registro["codigo"] != codigo:
            return jsonify(
                mensaje="El código de la junta debe coincidir con el de la consulta."
            ), 400

        if not modificar("juntas", codigo, registro):
            return jsonify(mensaje="No se encontró una junta con ese código."), 404

    except ValueError as error:
        return jsonify(mensaje=str(error)), 400
    except PyMongoError:
        abort(503)

    return jsonify(registro)


def eliminar_junta(codigo):
    try:
        encontrada = eliminar("juntas", codigo)
    except PyMongoError:
        abort(503)

    if not encontrada:
        return jsonify(mensaje="No se encontró una junta con ese código."), 404

    return "", 204