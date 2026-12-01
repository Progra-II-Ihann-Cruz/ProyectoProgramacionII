from datetime import date

from flask import abort, jsonify, request
from pymongo.errors import DuplicateKeyError, PyMongoError

from models.junta import Junta, buscar_junta, listar_juntas


def registrar_junta():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({'mensaje': 'Enviá los datos de la junta como JSON.'}), 400

    campos_texto = ('codigo', 'nombre', 'personeria', 'vencimiento',
                    'distrito', 'ubicacion', 'director')
    for campo in campos_texto:
        valor = datos.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            return jsonify({'mensaje': f'El campo {campo} requiere texto.'}), 400
        datos[campo] = valor.strip()

    try:
        vencimiento = date.fromisoformat(datos['vencimiento'])
        if vencimiento.isoformat() != datos['vencimiento']:
            raise ValueError('Formato de fecha incorrecto')
    except ValueError:
        return jsonify({'mensaje': 'Usá AAAA-MM-DD para el vencimiento.'}), 400

    for campo in ('telefonos', 'correos'):
        valores = datos.get(campo)
        if not isinstance(valores, list) or any(
                not isinstance(valor, str) or not valor.strip() for valor in valores):
            return jsonify({'mensaje': f'El campo {campo} requiere una lista de textos.'}), 400

    cuentas = datos.get('cuentas')
    if not isinstance(cuentas, list) or not cuentas:
        return jsonify({'mensaje': 'Ingresá al menos una cuenta bancaria.'}), 400

    cuentas_junta = []
    for cuenta in cuentas:
        if not isinstance(cuenta, dict):
            return jsonify({'mensaje': 'Cada cuenta requiere banco y numero_cuenta.'}), 400
        banco = cuenta.get('banco')
        numero = cuenta.get('numero_cuenta')
        if (not isinstance(banco, str) or not banco.strip()
                or not isinstance(numero, str) or not numero.strip()):
            return jsonify({'mensaje': 'El banco y numero_cuenta deben ser textos.'}), 400
        cuentas_junta.append({'banco': banco.strip(), 'numero_cuenta': numero.strip()})

    anio = datos.get('anio_matricula')
    cantidad = datos.get('cantidad_alumnos')
    if type(anio) is not int or not 1000 <= anio <= 9999:
        return jsonify({'mensaje': 'El año de matrícula debe ser un entero de cuatro dígitos.'}), 400
    if type(cantidad) is not int or cantidad < 0:
        return jsonify({'mensaje': 'La cantidad de alumnos debe ser un entero no negativo.'}), 400

    junta = Junta(datos['codigo'], datos['nombre'], datos['personeria'],
                  datos['vencimiento'], datos['distrito'], datos['ubicacion'],
                  datos['telefonos'], datos['correos'], cuentas_junta,
                  datos['director'], anio, cantidad)

    try:
        junta.guardar()
    except DuplicateKeyError:
        return jsonify({'mensaje': 'Ya existe una junta con ese código.'}), 409
    except PyMongoError as error:
        print(error)
        abort(503)

    return jsonify({'mensaje': 'Junta registrada.', 'codigo': junta.codigo}), 201


def consultar_junta(codigo):
    try:
        junta = buscar_junta(codigo)
    except PyMongoError as error:
        print(error)
        abort(503)

    if junta is None:
        return jsonify({'mensaje': 'No se encontró una junta con ese código.'}), 404

    return jsonify(junta), 200


def consultar_juntas():
    try:
        juntas = listar_juntas()
    except PyMongoError as error:
        print(error)
        abort(503)

    return jsonify(juntas), 200
