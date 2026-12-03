from datetime import date
import re

from database.conexion import contextDB


def texto(valor, campo):
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"Ingresá {campo}.")
    return valor.strip()


def fecha(valor, campo):
    valor = texto(valor, campo)
    try:
        if date.fromisoformat(valor).isoformat() == valor:
            return valor
    except ValueError:
        pass
    raise ValueError(f"Usá AAAA-MM-DD en {campo}.")


def entero(valor, campo, minimo=0, maximo=None):
    if type(valor) is not int or valor < minimo or (maximo is not None and valor > maximo):
        raise ValueError(f"Revisá el número ingresado en {campo}.")
    return valor


def validar_beneficiario(datos):
    campos = ("codigo", "nombre", "personeria", "distrito", "ubicacion")
    registro = {k: texto(datos.get(k), k) for k in campos}
    registro["vencimiento"] = fecha(datos.get("vencimiento"), "vencimiento")

    for campo in ("telefonos", "correos"):
        valores = datos.get(campo)
        if not isinstance(valores, list):
            raise ValueError(f"{campo.capitalize()} debe ser una lista de textos.")
        registro[campo] = [texto(valor, campo) for valor in valores]

    cuentas = datos.get("cuentas")
    if not isinstance(cuentas, list) or not cuentas:
        raise ValueError("Ingresá al menos una cuenta bancaria.")

    registro["cuentas"] = []
    for cuenta in cuentas:
        if not isinstance(cuenta, dict):
            raise ValueError("Cada cuenta requiere banco y número de cuenta.")
        registro["cuentas"].append({
            "banco": texto(cuenta.get("banco"), "el banco"),
            "numero_cuenta": texto(cuenta.get("numero_cuenta"), "el número de cuenta"),
        })

    return registro


def validar_registro(tipo, datos):
    if tipo in ("instituciones", "hogares"):
        registro = validar_beneficiario(datos)
        registro.update({
            k: texto(datos.get(k), k) for k in ("presidente", "tesorero")
        })

        if tipo == "instituciones":
            registro["descripcion_funciones"] = texto(
                datos.get("descripcion_funciones"), "las funciones"
            )
        else:
            opciones = {
                "tipo_poblacion": ("Personas adultas mayores", "Infantes", "Ambas"),
                "tipo_atencion": ("Temporal", "Permanente", "Ambas"),
            }
            for campo, valores in opciones.items():
                valor = datos.get(campo)
                if valor not in valores:
                    raise ValueError(f"Seleccioná una opción válida en {campo}.")
                registro[campo] = valor

            registro["puntaje"] = entero(datos.get("puntaje"), "puntaje", 1, 5)
            registro["poblacion_anual"] = entero(
                datos.get("poblacion_anual"), "población anual"
            )
            registro["horario_atencion"] = texto(
                datos.get("horario_atencion"), "el horario"
            )
        return registro

    registro = {
        "anio": entero(datos.get("anio"), "año presupuestario", 1000, 9999)
    }
    if tipo == "beneficios":
        monto = datos.get("monto")
        if (
            not isinstance(monto, str)
            or not re.fullmatch(r"[0-9]+\.[0-9]{2}", monto)
            or not monto.replace(".", "").strip("0")
        ):
            raise ValueError("Ingresá un monto positivo con dos decimales.")
        registro["monto"] = monto
    else:
        for documento in ("plan", "liquidacion"):
            inicio, fin = f"inicio_{documento}", f"fin_{documento}"
            registro[inicio] = fecha(datos.get(inicio), inicio)
            registro[fin] = fecha(datos.get(fin), fin)
            if registro[inicio] > registro[fin]:
                raise ValueError(
                    f"El inicio de {documento} debe ser anterior o igual a su fecha límite."
                )

    return registro


def crear(tipo, clave, datos):
    contextDB()[tipo].insert_one({"_id": clave, **datos})


def consultar(tipo, clave):
    return contextDB()[tipo].find_one({"_id": clave}, {"_id": 0})


def modificar(tipo, clave, datos):
    resultado = contextDB()[tipo].update_one({"_id": clave}, {"$set": datos})
    return resultado.matched_count == 1


def eliminar(tipo, clave):
    resultado = contextDB()[tipo].delete_one({"_id": clave})
    return resultado.deleted_count == 1