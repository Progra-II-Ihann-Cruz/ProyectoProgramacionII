"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: resultados.py
Goals........: Display saved distribution results and liquidation summaries
Professor....: Jorge Ruiz (york)
Student......: Jefferson Ortega Gómez
================================================================================================"""

import re
import tkinter as tk
from decimal import Decimal, InvalidOperation
from tkinter import font, messagebox, ttk
from urllib.error import HTTPError


TIPOS = {
    "Juntas": ("junta", "/api/juntas"),
    "Instituciones": ("institucion", "/api/instituciones"),
    "Hogares": ("hogar", "/api/hogares"),
}

ETIQUETAS = {tipo: nombre for nombre, (tipo, _) in TIPOS.items()}

RUTAS_REPARTO = {
    "Juntas": (
        "/api/distribucion/juntas/calcular",
        "/api/distribucion/juntas/guardar",
    ),
}

EJEMPLO_DISTRIBUCION = (
    {
        "tipo_beneficiario": "junta",
        "codigo_beneficiario": "JUN-001",
        "nombre": "Junta de ejemplo",
        "elegible": True,
        "monto_solicitado": "250000.00",
        "monto_otorgado": "200000.00",
        "motivos_rechazo": [],
    },
    {
        "tipo_beneficiario": "hogar",
        "codigo_beneficiario": "HOG-001",
        "nombre": "Hogar de ejemplo",
        "elegible": False,
        "monto_solicitado": None,
        "monto_otorgado": "0.00",
        "motivos_rechazo": ["No se presentó el plan de inversión."],
    },
)

EJEMPLO_LIQUIDACION = {
    "monto_solicitado": "250000.00",
    "monto_otorgado": "200000.00",
    "monto_aplicado": "185000.00",
    "saldo_sin_usar": "15000.00",
}


def leer_anio(variable):
    texto = variable.get().strip()
    if not re.fullmatch(r"[1-9][0-9]{3}", texto):
        raise ValueError("Ingresá un año presupuestario de cuatro dígitos.")
    return int(texto)


def mostrar_monto(valor):
    if valor is None:
        return "Sin dato"

    try:
        monto = Decimal(str(valor))
    except InvalidOperation as error:
        raise ValueError("La API devolvió un monto inválido.") from error

    if not monto.is_finite():
        raise ValueError("La API devolvió un monto inválido.")

    return "₡ " + f"{monto:,.2f}".translate(str.maketrans(",.", ".,"))


def nombres_beneficiarios(cliente, filas):
    nombres = {}
    tipos_visibles = {fila["tipo_beneficiario"] for fila in filas}

    for tipo, ruta in TIPOS.values():
        if tipo in tipos_visibles:
            for registro in cliente.solicitar("GET", ruta):
                nombres[tipo, registro["codigo"]] = registro["nombre"]

    return nombres


class PantallaDistribucion(ttk.Frame):
    def __init__(self, padre, cliente, modo_demo=False):
        super().__init__(padre, padding=16)
        self.cliente = cliente
        self.modo_demo = modo_demo
        self.anio = tk.StringVar(self, value="2027" if modo_demo else "")
        self.tipo = tk.StringVar(self, value="Todos")
        self.estado = tk.StringVar(
            self,
            value=(
                "Ingresá un año para consultar los resultados guardados."
                if modo_demo
                else "Ingresá un año para consultar. Para ejecutar el reparto, elegí Juntas."
            ),
        )
        self.motivo = tk.StringVar(self)
        self.motivos = {}

        ttk.Label(
            self, text="Distribución de fondos", font=("Arial", 16, "bold")
        ).pack(anchor="w")

        filtros = ttk.Frame(self)
        filtros.pack(fill="x", pady=(12, 8))

        ttk.Label(filtros, text="Año").pack(side="left")
        anio = ttk.Entry(filtros, textvariable=self.anio, width=7)
        anio.pack(side="left", padx=(6, 12))
        anio.bind("<Return>", self.consultar)

        ttk.Label(filtros, text="Tipo").pack(side="left")
        ttk.Combobox(
            filtros,
            textvariable=self.tipo,
            values=("Todos", *TIPOS),
            state="readonly",
            width=14,
        ).pack(side="left", padx=(6, 12))

        ttk.Button(
            filtros, text="Consultar", command=self.consultar
        ).pack(side="left")

        ttk.Button(
            filtros,
            text="Ejecutar reparto",
            command=self.ejecutar_reparto,
            state="disabled" if modo_demo else "normal",
        ).pack(side="left", padx=(8, 0))

        ttk.Label(self, textvariable=self.estado, wraplength=520).pack(
            anchor="w", pady=(0, 8)
        )

        contenedor_tabla = ttk.Frame(self)
        contenedor_tabla.pack(fill="both", expand=True)

        self.columnas = (
            ("tipo", "Tipo", 95),
            ("beneficiario", "Beneficiario", 160),
            ("solicitado", "Solicitado", 100),
            ("otorgado", "Otorgado", 100),
            ("estado", "Estado", 90),
        )

        self.tabla = ttk.Treeview(
            contenedor_tabla,
            columns=[columna[0] for columna in self.columnas],
            show="headings",
            selectmode="browse",
        )

        for clave, titulo, ancho in self.columnas:
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(
                clave,
                width=ancho,
                minwidth=68,
                stretch=clave == "beneficiario",
                anchor="e" if clave in ("solicitado", "otorgado") else "w",
            )

        vertical = ttk.Scrollbar(
            contenedor_tabla, orient="vertical", command=self.tabla.yview
        )
        horizontal = ttk.Scrollbar(
            contenedor_tabla, orient="horizontal", command=self.tabla.xview
        )

        self.tabla.configure(
            yscrollcommand=vertical.set, xscrollcommand=horizontal.set
        )
        contenedor_tabla.rowconfigure(0, weight=1)
        contenedor_tabla.columnconfigure(0, weight=1)

        self.tabla.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")

        self.tabla.bind("<<TreeviewSelect>>", self.mostrar_motivos)
        ttk.Label(
            self, textvariable=self.motivo, wraplength=520, justify="left"
        ).pack(anchor="w", pady=(8, 0))

    def ejecutar_reparto(self):
        categoria = self.tipo.get()
        if categoria == "Todos":
            self.estado.set("Elegí Juntas en Tipo para ejecutar el reparto.")
            return

        rutas = RUTAS_REPARTO.get(categoria)
        if rutas is None:
            self.estado.set(f"El cálculo de {categoria.lower()} todavía no está disponible.")
            return

        ruta_calcular, ruta_guardar = rutas
        try:
            anio = leer_anio(self.anio)
            datos = {"anio": anio}
            calculo = self.cliente.solicitar("POST", ruta_calcular, datos=datos)
            asignaciones = calculo["asignaciones"]
            rechazos = calculo["rechazos"]
            if not isinstance(asignaciones, list) or not isinstance(rechazos, list):
                raise ValueError("La API devolvió un cálculo inválido.")
        except (KeyError, TypeError):
            self.estado.set(
                "No se pudo calcular el reparto. La API devolvió un cálculo inválido."
            )
            return
        except ValueError as error:
            self.estado.set(f"No se pudo calcular el reparto. {error}")
            return

        confirmar = messagebox.askyesno(
            "Confirmar reparto",
            f"{categoria} · año {anio}\n"
            f"Asignaciones: {len(asignaciones)}\n"
            f"Rechazos: {len(rechazos)}\n\n"
            "Si ya hay un reparto calculado para ese año, se reemplazará.\n"
            "¿Querés guardar el reparto en la base de datos?",
            parent=self,
        )
        if not confirmar:
            return

        try:
            self.cliente.guardar(ruta_guardar, datos)
        except ValueError as error:
            self.estado.set(f"No se pudo confirmar el guardado del reparto. {error}")
            return

        self.consultar()
        self.estado.set(f"Reparto guardado. {self.estado.get()}")

    def consultar(self, evento=None):
        for item in self.tabla.get_children():
            self.tabla.delete(item)

        self.motivos.clear()
        self.motivo.set("")

        try:
            anio = leer_anio(self.anio)
            if self.modo_demo:
                filas = EJEMPLO_DISTRIBUCION if anio == 2027 else ()
            else:
                filas = self.cliente.solicitar("GET", "/api/distribuciones", anio)

            if self.tipo.get() != "Todos":
                tipo = TIPOS[self.tipo.get()][0]
                filas = [fila for fila in filas if fila["tipo_beneficiario"] == tipo]

            nombres = {} if self.modo_demo else nombres_beneficiarios(self.cliente, filas)
            registros = [self.preparar_fila(fila, nombres) for fila in filas]
        except (ValueError, KeyError, TypeError) as error:
            self.estado.set(f"No se pudo consultar la distribución. {error}")
            return

        tipografia = font.Font(
            font=ttk.Style(self).lookup("Treeview", "font") or "TkDefaultFont"
        )
        for indice, (clave, _, ancho) in enumerate(self.columnas):
            datos = (valores[indice] for valores, _ in registros)
            ancho_datos = max(
                (tipografia.measure(dato) + 20 for dato in datos), default=0
            )
            self.tabla.column(clave, width=max(ancho, ancho_datos))

        for valores, motivos in registros:
            item = self.tabla.insert("", "end", values=valores)
            self.motivos[item] = motivos

        self.estado.set(
            f"{len(registros)} resultados para {anio}."
            if registros else f"No hay resultados guardados para {anio} con ese filtro."
        )

    def preparar_fila(self, fila, nombres):
        tipo = fila["tipo_beneficiario"]
        codigo = fila["codigo_beneficiario"]
        nombre = nombres.get((tipo, codigo)) or fila.get("nombre") or codigo
        estado = "Elegible" if fila["elegible"] else "Rechazado"

        valores = (
            ETIQUETAS[tipo],
            f"{nombre} ({codigo})" if nombre != codigo else codigo,
            mostrar_monto(fila.get("monto_solicitado")),
            mostrar_monto(fila.get("monto_otorgado")),
            estado,
        )

        motivos = fila.get("motivos_rechazo") or []
        return valores, motivos

    def mostrar_motivos(self, evento=None):
        seleccion = self.tabla.selection()
        motivos = self.motivos.get(seleccion[0], []) if seleccion else []
        self.motivo.set("\n".join(f"• {motivo}" for motivo in motivos))


def leer_plan_si_existe(cliente, tramo, codigo):
    try:
        return cliente.solicitar("GET", f"/api/planes-inversion/{tramo}", codigo)
    except ValueError as error:
        causa = error.__cause__
        if isinstance(causa, HTTPError) and causa.code == 404:
            return None
        raise


class PantallaLiquidaciones(ttk.Frame):
    CAMPOS = (
        ("monto_solicitado", "Solicitado"),
        ("monto_otorgado", "Otorgado"),
        ("monto_aplicado", "Aplicado"),
        ("saldo_sin_usar", "Sin usar"),
    )

    def __init__(self, padre, cliente, modo_demo=False):
        super().__init__(padre, padding=16)
        self.cliente = cliente
        self.modo_demo = modo_demo
        self.anio = tk.StringVar(self, value="2027" if modo_demo else "")
        self.tipo = tk.StringVar(self, value="Juntas")
        self.codigo = tk.StringVar(self, value="JUN-001" if modo_demo else "")
        self.estado = tk.StringVar(self)
        self.montos = {
            clave: tk.StringVar(self, value="—") for clave, _ in self.CAMPOS
        }

        ttk.Label(
            self, text="Resumen de liquidación", font=("Arial", 16, "bold")
        ).pack(anchor="w")

        filtros = ttk.Frame(self)
        filtros.pack(fill="x", pady=(12, 12))
        filtros.columnconfigure(1, weight=1)

        ttk.Label(filtros, text="Año presupuestario").grid(
            row=0, column=0, sticky="w", pady=3
        )
        anio = ttk.Entry(filtros, textvariable=self.anio, width=8)
        anio.grid(row=0, column=1, sticky="w", padx=8)

        ttk.Label(filtros, text="Tipo de beneficiario").grid(
            row=1, column=0, sticky="w", pady=3
        )
        ttk.Combobox(
            filtros,
            textvariable=self.tipo,
            values=tuple(TIPOS),
            state="readonly",
            width=15,
        ).grid(row=1, column=1, sticky="w", padx=8)

        ttk.Label(filtros, text="Código").grid(
            row=2, column=0, sticky="w", pady=3
        )
        codigo = ttk.Entry(filtros, textvariable=self.codigo)
        codigo.grid(row=2, column=1, sticky="ew", padx=(8, 0))

        anio.bind("<Return>", lambda evento: codigo.focus_set())
        codigo.bind("<Return>", self.consultar)

        ttk.Button(filtros, text="Consultar", command=self.consultar).grid(
            row=3, column=1, sticky="e", pady=(8, 0)
        )

        resultado = ttk.Frame(self)
        resultado.pack(fill="x")

        for fila, (clave, titulo) in enumerate(self.CAMPOS):
            ttk.Label(resultado, text=titulo).grid(row=fila, column=0, sticky="w", pady=5)
            ttk.Label(resultado, textvariable=self.montos[clave]).grid(
                row=fila, column=1, sticky="w", padx=20
            )

        ttk.Label(self, textvariable=self.estado, wraplength=520).pack(
            anchor="w", pady=(8, 0)
        )

    def consultar(self, evento=None):
        for monto in self.montos.values():
            monto.set("—")

        try:
            anio = leer_anio(self.anio)
            tipo = TIPOS[self.tipo.get()][0]
            codigo = self.codigo.get().strip()
            if not codigo:
                raise ValueError("Ingresá el código del beneficiario.")

            if self.modo_demo:
                if (tipo, anio, codigo) != ("junta", 2027, "JUN-001"):
                    raise ValueError("No hay una liquidación de ejemplo para esa búsqueda.")
                datos = EJEMPLO_LIQUIDACION
            else:
                tramo = f"{tipo}/{anio}"
                liquidacion = self.cliente.solicitar(
                    "GET", f"/api/liquidaciones/{tramo}", codigo
                )
                plan = leer_plan_si_existe(self.cliente, tramo, codigo)
                solicitado = plan.get("monto_solicitado") if plan else None
                datos = {**liquidacion, "monto_solicitado": solicitado}

            montos = {
                clave: mostrar_monto(datos.get(clave))
                for clave, _ in self.CAMPOS
            }
        except (ValueError, KeyError, TypeError) as error:
            self.estado.set(f"No se pudo consultar la liquidación. {error}")
            return

        for clave, monto in montos.items():
            self.montos[clave].set(monto)

        nota = (
            " No hay plan registrado para mostrar el monto solicitado."
            if datos.get("monto_solicitado") is None else ""
        )
        self.estado.set(f"{self.tipo.get()} · {codigo} · {anio}.{nota}")