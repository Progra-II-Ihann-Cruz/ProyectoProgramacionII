"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: campos.py
Goals........: Define and validate master data form fields
Professor....: Jorge Ruiz (york)
Student......: Jefferson Ortega Gómez
================================================================================================"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
import re


@dataclass(frozen=True)
class Campo:
    clave: str
    etiqueta: str
    tipo: str = "texto"
    opciones: tuple[str, ...] = ()


DATOS_GENERALES = (
    Campo("personeria_juridica", "Número de personería jurídica"),
    Campo("nombre", "Nombre de la entidad"),
    Campo("vencimiento_personeria", "Vence la personería (AAAA-MM-DD)", "fecha"),
    Campo("distrito", "Distrito"),
    Campo("ubicacion", "Ubicación"),
    Campo("telefono", "Teléfono de contacto", "telefono"),
)

BANCO = ("Cuenta corriente", (
    Campo("banco", "Banco"),
    Campo("cuenta_corriente", "Número de cuenta corriente"),
))


def contacto(cargo):
    return (cargo.capitalize(), (
        Campo(f"nombre_{cargo}", "Nombre completo"),
        Campo(f"cedula_{cargo}", "Número de identificación"),
        Campo(f"telefono_{cargo}", "Teléfono", "telefono"),
        Campo(f"correo_{cargo}", "Correo electrónico", "correo"),
    ))


def datos_entidad(incluir_correo=False):
    campos = DATOS_GENERALES
    if incluir_correo:
        campos += (Campo("correo", "Correo de contacto", "correo"),)
    return ("Entidad", campos)


ENTIDAD = ("Entidad", (
    Campo("codigo", "Código"),
    Campo("nombre", "Nombre de la entidad"),
    Campo("personeria", "Número de personería jurídica"),
    Campo("vencimiento", "Vence la personería (AAAA-MM-DD)", "fecha"),
    Campo("distrito", "Distrito"),
    Campo("ubicacion", "Ubicación"),
))

CONTACTO = ("Contacto", (
    Campo("telefonos", "Teléfonos separados por comas", "lista"),
    Campo("correos", "Correos separados por comas", "lista"),
))

CUENTAS_JUNTA = ("Cuenta corriente", (
    Campo("cuentas", "Cuentas (banco | número)", "cuentas"),
))

DIRECTIVA = (contacto("presidente"), contacto("tesorero"))

CATEGORIAS_INSTITUCION = (
    "deportes", "limpieza_playa", "imas", "ccss", "bomberos", "ict", "catup",
    "mopt", "casa_cultura", "parque_marino", "cruz_roja", "mantenimiento_vial",
    "museo_maritimo", "biblioteca_cantonal", "otra",
)

FORMULARIOS = {
    "Juntas": (
        ENTIDAD,
        CONTACTO,
        CUENTAS_JUNTA,
        ("Dirección", (
            Campo("director", "Nombre del director"),
        )),
        ("Matrícula", (
            Campo("anio_matricula", "Año de matrícula", "anio"),
            Campo("cantidad_alumnos", "Cantidad de alumnos", "entero"),
        )),
    ),
    "Instituciones": (
        datos_entidad(True), BANCO, *DIRECTIVA,
        ("Funciones", (
            Campo("descripcion_funciones", "Descripción de funciones"),
            Campo("categoria_distribucion", "Categoría de distribución", "opcion",
                  CATEGORIAS_INSTITUCION),
        )),
    ),
    "Hogares": (
        datos_entidad(True), BANCO, *DIRECTIVA,
        ("Atención", (
            Campo("tipo_poblacion", "Población que atiende", "opcion",
                  ("Personas adultas mayores", "Infantes", "Ambas")),
            Campo("tipo_atencion", "Tipo de atención", "opcion",
                  ("Temporal", "Permanente", "Ambas")),
            Campo("puntaje", "Puntaje de atención", "puntaje", ("1", "2", "3", "4", "5")),
            Campo("horario_atencion", "Horario de atención"),
            Campo("poblacion_anual", "Personas atendidas en el año", "entero"),
        )),
    ),
    "Parámetros": (
        ("Año", (Campo("anio", "Año presupuestario", "anio"),)),
        ("Plan de inversión", (
            Campo("inicio_plan", "Inicio de recepción (AAAA-MM-DD)", "fecha"),
            Campo("fin_plan", "Fecha límite (AAAA-MM-DD)", "fecha"),
        )),
        ("Informe de liquidación", (
            Campo("inicio_liquidacion", "Inicio de recepción (AAAA-MM-DD)", "fecha"),
            Campo("fin_liquidacion", "Fecha límite (AAAA-MM-DD)", "fecha"),
        )),
    ),
    "Beneficio anual": (
        ("Fondo INCOP", (
            Campo("anio", "Año presupuestario", "anio"),
            Campo("monto", "Monto en colones (ej. 1000000,50)", "monto"),
        )),
    ),
}


def convertir(campo, valor):
    valor = valor.strip()

    if campo.clave == "categoria_distribucion" and not valor:
        return "otra"

    if campo.tipo == "lista":
        return [dato.strip() for dato in valor.split(",") if dato.strip()]

    if campo.tipo == "cuentas":
        cuentas = []
        for dato in valor.split(","):
            banco, separador, numero = dato.partition("|")
            if not separador or not banco.strip() or not numero.strip():
                raise ValueError(
                    "Escribí cada cuenta como banco | número. "
                    "Separá las cuentas con comas."
                )
            cuentas.append({
                "banco": banco.strip(),
                "numero_cuenta": numero.strip(),
            })
        return cuentas

    if campo.clave in ("codigo", "personeria_juridica") and ("/" in valor or valor in (".", "..")):
        raise ValueError("Revisá el identificador.")

    if not valor:
        raise ValueError(f"Completá «{campo.etiqueta}».")

    tipo = campo.tipo
    if campo.opciones and valor not in campo.opciones:
        raise ValueError(f"Seleccioná una opción para «{campo.etiqueta}».")

    if tipo == "anio":
        if not re.fullmatch(r"[1-9][0-9]{3}", valor):
            raise ValueError(f"Escribí un año de cuatro dígitos en «{campo.etiqueta}».")
        return int(valor)

    if tipo in ("entero", "puntaje"):
        if not re.fullmatch(r"[0-9]+", valor):
            raise ValueError(f"Escribí un número entero en «{campo.etiqueta}».")
        return int(valor)

    if tipo == "fecha":
        try:
            fecha = date.fromisoformat(valor)
            if fecha.isoformat() == valor:
                return valor
        except ValueError:
            pass
        raise ValueError(f"Usá una fecha válida (AAAA-MM-DD) en «{campo.etiqueta}».")

    if tipo == "correo" and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", valor):
        raise ValueError(f"Revisá el correo en «{campo.etiqueta}».")

    if tipo == "telefono" and not re.fullmatch(r"\+?[0-9][0-9 ()-]{5,}[0-9]", valor):
        raise ValueError(f"Revisá el número en «{campo.etiqueta}».")

    if tipo == "monto":
        if not re.fullmatch(r"[0-9]+(?:[.,][0-9]{1,2})?", valor):
            raise ValueError("Escribí el monto sin separador de miles y con hasta dos decimales.")
        monto = Decimal(valor.replace(",", "."))
        if monto <= 0:
            raise ValueError("El monto debe ser mayor que cero.")
        return f"{monto:.2f}"

    return valor


def validar_periodos(datos):
    for inicio, fin, documento in (
        ("inicio_plan", "fin_plan", "plan de inversión"),
        ("inicio_liquidacion", "fin_liquidacion", "informe de liquidación"),
    ):
        if datos[inicio] > datos[fin]:
            raise ValueError(
                f"La fecha inicial del {documento} debe ser anterior o igual a la fecha límite."
            )

def mostrar_valor(campo, valor):
    if valor is None:
        return ""

    if campo.tipo == "lista":
        return ", ".join(valor)

    if campo.tipo == "cuentas":
        return ", ".join(
            f"{cuenta['banco']} | {cuenta['numero_cuenta']}" for cuenta in valor
        )

    return str(valor)
