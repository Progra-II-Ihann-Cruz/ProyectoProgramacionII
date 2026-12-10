"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: menu.py
Goals........: Build the Tkinter menu and configure navigation and theme
Professor....: Jorge Ruiz (york)
Student......: Jefferson Ortega Gómez
================================================================================================"""

import argparse
import os
import tkinter as tk
from functools import partial
from tkinter import ttk

from controllers.cliente_api import ClienteAPI
from controllers.datos_maestros_vista import RUTAS, enviar_formulario
from views.campos import FORMULARIOS
from views.carga_excel import agregar_carga_excel
from views.formulario import Formulario
from views.resultados import PantallaDistribucion, PantallaLiquidaciones


FONDO = "#15171C"
LATERAL = "#101217"
CAMPO = "#20242C"
BORDE = "#353B47"
TEXTO = "#F0F3F8"
SECUNDARIO = "#AAB4C5"
AZUL = "#2857CD"
AZUL_CLARO = "#78A6FF"


def configurar_tema(ventana):
    ventana.configure(background=FONDO)
    ventana.option_add("*TCombobox*Listbox.background", CAMPO)
    ventana.option_add("*TCombobox*Listbox.foreground", TEXTO)
    ventana.option_add("*TCombobox*Listbox.selectBackground", AZUL)
    ventana.option_add("*TCombobox*Listbox.selectForeground", "#FFFFFF")

    estilo = ttk.Style(ventana)
    estilo.theme_use("clam")
    estilo.configure(
        ".",
        font=("Arial", 10),
        background=FONDO,
        foreground=TEXTO,
        bordercolor=BORDE,
        lightcolor=FONDO,
        darkcolor=FONDO,
        focuscolor=AZUL_CLARO,
    )

    estilo.configure("Lateral.TFrame", background=LATERAL)
    estilo.configure(
        "Marca.TLabel",
        background=LATERAL,
        foreground=TEXTO,
        font=("Arial", 18, "bold"),
    )
    estilo.configure("Demo.TLabel", foreground=SECUNDARIO)

    estilo.configure(
        "Treeview",
        background=CAMPO,
        fieldbackground=CAMPO,
        foreground=TEXTO,
        rowheight=27,
    )
    estilo.configure("Treeview.Heading", background=LATERAL, foreground=TEXTO)
    estilo.map(
        "Treeview",
        background=[("selected", AZUL)],
        foreground=[("selected", "#FFFFFF")],
    )

    estilo.configure(
        "TButton",
        background=AZUL,
        foreground="#FFFFFF",
        bordercolor=AZUL,
        padding=(16, 8),
    )
    estilo.map(
        "TButton",
        background=[
            ("disabled", CAMPO),
            ("pressed", "#1F45A5"),
            ("active", "#3468E0"),
        ],
        foreground=[("disabled", SECUNDARIO)],
    )

    estilo.configure(
        "Navegacion.TButton",
        background=LATERAL,
        foreground=SECUNDARIO,
        bordercolor=LATERAL,
        anchor="w",
        padding=(12, 10),
    )
    estilo.map(
        "Navegacion.TButton",
        background=[("active", CAMPO)],
        foreground=[("active", TEXTO)],
    )
    estilo.configure(
        "Activa.Navegacion.TButton",
        background="#1C3055",
        foreground="#D9E7FF",
        bordercolor="#1C3055",
    )
    estilo.map(
        "Activa.Navegacion.TButton",
        background=[("active", "#243E6C")],
        foreground=[("active", "#FFFFFF")],
    )

    estilo.configure("TNotebook", background=FONDO, borderwidth=1)
    estilo.configure(
        "TNotebook.Tab", background=CAMPO, foreground=SECUNDARIO, padding=(12, 7)
    )
    estilo.map(
        "TNotebook.Tab",
        background=[("selected", "#25385B"), ("active", "#2A303B")],
        foreground=[("selected", TEXTO), ("active", TEXTO)],
    )

    estilo.configure(
        "TEntry", fieldbackground=CAMPO, insertcolor=TEXTO, padding=(8, 6)
    )
    estilo.map(
        "TEntry",
        fieldbackground=[("readonly", CAMPO)],
        bordercolor=[("focus", AZUL_CLARO)],
    )

    estilo.configure(
        "TCombobox",
        fieldbackground=CAMPO,
        background=CAMPO,
        arrowcolor=TEXTO,
        padding=(8, 6),
    )
    estilo.map(
        "TCombobox",
        fieldbackground=[("readonly", CAMPO)],
        foreground=[("readonly", TEXTO)],
        selectbackground=[("readonly", CAMPO)],
        selectforeground=[("readonly", TEXTO)],
        bordercolor=[("focus", AZUL_CLARO)],
    )


class Menu(ttk.Frame):
    def __init__(self, ventana, cliente, modo_demo=False):
        super().__init__(ventana)
        self.pack(fill="both", expand=True)
        self.botones = {}
        self.formularios = {}

        lateral = ttk.Frame(self, style="Lateral.TFrame", padding=(16, 24))
        lateral.pack(side="left", fill="y")

        ttk.Label(lateral, text="Ley Caldera", style="Marca.TLabel").pack(
            anchor="w", padx=8, pady=(0, 24)
        )

        contenido = ttk.Frame(self, padding=(16, 12))
        contenido.pack(side="left", fill="both", expand=True)
        contenido.columnconfigure(0, weight=1)
        contenido.rowconfigure(1, weight=1)

        if modo_demo:
            ttk.Label(
                contenido,
                text="Modo de prueba · registros temporales",
                style="Demo.TLabel",
            ).grid(row=0, column=0, sticky="e", padx=16)

        for nombre, grupos in FORMULARIOS.items():
            guardar = partial(enviar_formulario, RUTAS[nombre], cliente)
            formulario = Formulario(contenido, nombre, grupos, guardar, modo_demo)
            self.agregar_pantalla(lateral, nombre, formulario)

        self.agregar_pantalla(
            lateral,
            "Distribución",
            PantallaDistribucion(contenido, cliente, modo_demo),
        )
        self.agregar_pantalla(
            lateral,
            "Resumen de liquidación",
            PantallaLiquidaciones(contenido, cliente, modo_demo),
        )

        agregar_carga_excel(lateral, cliente, modo_demo)
        self.mostrar("Juntas")

    def agregar_pantalla(self, lateral, nombre, formulario):
        boton = ttk.Button(
            lateral,
            text=nombre,
            style="Navegacion.TButton",
            command=partial(self.mostrar, nombre),
        )
        boton.pack(fill="x", pady=3)
        self.botones[nombre] = boton

        formulario.grid(row=1, column=0, sticky="nsew")
        self.formularios[nombre] = formulario

    def mostrar(self, nombre):
        self.formularios[nombre].tkraise()

        for seccion, boton in self.botones.items():
            if seccion == nombre:
                boton.configure(style="Activa.Navegacion.TButton")
            else:
                boton.configure(style="Navegacion.TButton")


def iniciar(url_api=None, modo_demo=False):
    url_api = url_api or os.getenv("CALDERA_API", "http://127.0.0.1:5000")
    cliente = ClienteAPI(url_api)

    ventana = tk.Tk()
    ventana.title("Ley Caldera")
    ventana.geometry("1020x630")
    ventana.minsize(900, 550)
    configurar_tema(ventana)
    Menu(ventana, cliente, modo_demo)
    ventana.mainloop()


if __name__ == "__main__":
    opciones = argparse.ArgumentParser(
        description="Menú de datos maestros de Ley Caldera"
    )
    opciones.add_argument(
        "--demo",
        action="store_true",
        help="Usa registros temporales para probar la ventana",
    )
    opciones.add_argument("--api", help="Dirección base de la API del grupo")
    argumentos = opciones.parse_args()
    iniciar(argumentos.api, argumentos.demo)