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
    Campo("nombre", "Nombre de la entidad"),
    Campo("personeria_juridica", "Número de personería jurídica"),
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


DIRECTIVA = (contacto("presidente"), contacto("tesorero"))

FORMULARIOS = {
    "Juntas": (
        ("Entidad", (Campo("codigo", "Código de junta"),) + DATOS_GENERALES),
        BANCO,
        ("Director", (Campo("nombre_director", "Nombre completo"),)),
        ("Matrícula", (
            Campo("anio_matricula", "Año de matrícula", "anio"),
            Campo("cantidad_alumnos", "Cantidad de alumnos", "entero"),
        )),
    ),
    "Instituciones": (
        datos_entidad(True), BANCO, *DIRECTIVA,
        ("Funciones", (
            Campo("descripcion_funciones", "Descripción de funciones"),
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