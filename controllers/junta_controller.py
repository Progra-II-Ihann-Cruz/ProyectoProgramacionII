"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: junta_controller.py
Goals........: Validate and handle school board requests
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from datetime import date

from flask import abort, jsonify, request
from pymongo.errors import DuplicateKeyError, PyMongoError

from models.junta import Junta, buscar_junta, listar_juntas


def preparar_junta(datos):
    if not isinstance(datos, dict):
        raise ValueError('Enviá los datos de la junta como JSON.')

    campos_texto = ('codigo', 'nombre', 'personeria', 'vencimiento',
                    'distrito', 'ubicacion', 'director')
    for campo in campos_texto:
        valor = datos.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f'El campo {campo} requiere texto.')
        datos[campo] = valor.strip()

    try:
        vencimiento = date.fromisoformat(datos['vencimiento'])
        if vencimiento.isoformat() != datos['vencimiento']:
            raise ValueError('Formato de fecha incorrecto')
    except ValueError:
        raise ValueError('Usá AAAA-MM-DD para el vencimiento.')

    for campo in ('telefonos', 'correos'):
        valores = datos.get(campo)
        if not isinstance(valores, list) or any(
                not isinstance(valor, str) or not valor.strip() for valor in valores):
            raise ValueError(f'El campo {campo} requiere una lista de textos.')

    cuentas = datos.get('cuentas')
    if not isinstance(cuentas, list) or not cuentas:
        raise ValueError('Ingresá al menos una cuenta bancaria.')

    cuentas_junta = []
    for cuenta in cuentas:
        if not isinstance(cuenta, dict):
            raise ValueError('Cada cuenta requiere banco y numero_cuenta.')
        banco = cuenta.get('banco')
        numero = cuenta.get('numero_cuenta')
        if (not isinstance(banco, str) or not banco.strip()
                or not isinstance(numero, str) or not numero.strip()):
            raise ValueError('El banco y numero_cuenta deben ser textos.')
        cuentas_junta.append({'banco': banco.strip(), 'numero_cuenta': numero.strip()})

    anio = datos.get('anio_matricula')
    cantidad = datos.get('cantidad_alumnos')
    if type(anio) is not int or not 1000 <= anio <= 9999:
        raise ValueError('El año de matrícula debe ser un entero de cuatro dígitos.')
    if type(cantidad) is not int or not 0 <= cantidad < 2**63:
        raise ValueError('La cantidad de alumnos debe ser un entero no negativo válido.')

    return Junta(datos['codigo'], datos['nombre'], datos['personeria'],
                  datos['vencimiento'], datos['distrito'], datos['ubicacion'],
                  datos['telefonos'], datos['correos'], cuentas_junta,
                  datos['director'], anio, cantidad)

def registrar_junta():
    try:
        junta = preparar_junta(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400

    try:
        junta.guardar()
    except DuplicateKeyError:
        return jsonify({'mensaje': 'Ya existe una junta con ese código.'}), 409
    except PyMongoError as error:
        print(error)
        abort(503)

    return jsonify({'mensaje': 'Junta registrada.', 'codigo': junta.codigo}), 201


def actualizar_junta(codigo):
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({'mensaje': 'Enviá los datos de la junta como JSON.'}), 400

    if datos.get('codigo', codigo) != codigo:
        return jsonify({'mensaje': 'El código del JSON debe coincidir con el de la URL.'}), 400

    datos['codigo'] = codigo
    try:
        junta = preparar_junta(datos)
    except ValueError as error:
        return jsonify({'mensaje': str(error)}), 400

    try:
        actualizada = junta.actualizar()
    except PyMongoError as error:
        print(error)
        abort(503)

    if not actualizada:
        return jsonify({'mensaje': 'No se encontró una junta con ese código.'}), 404

    return jsonify({'mensaje': 'Junta actualizada.', 'codigo': junta.codigo}), 200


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
