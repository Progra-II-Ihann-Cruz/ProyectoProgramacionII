"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: carga_excel.py
Goals........: Show the Excel import dialog and submit documents to the API
Professor....: Jorge Ruiz (york)
Student......: Federick Umaña Gutiérrez; Ihann Cruz Rosales
================================================================================================"""

import re
from datetime import date
from tkinter import filedialog, messagebox, simpledialog, ttk

from services.carga_excel import TIPOS, leer_documento, leer_referencia_municipal


BENEFICIARIOS_MUNICIPALES = {
    "junta": ("/api/juntas", "Junta registrada", "Junta de prueba", "Registrá primero la junta en el menú."),
    "institucion": (
        "/api/instituciones", "Institución registrada", "Institución de prueba",
        "Registrá primero la institución en el menú."
    ),
}


class DialogoMunicipal(simpledialog.Dialog):
    def __init__(self, padre, referencia, beneficiarios, tipo_beneficiario, tipo_documento):
        self.referencia = referencia
        self.beneficiarios = beneficiarios
        self.etiqueta_beneficiario = BENEFICIARIOS_MUNICIPALES[tipo_beneficiario][1]
        titulo = f"Cargar {tipo_documento.lower()}"
        self.titulo_documento = titulo
        super().__init__(padre.winfo_toplevel(), titulo)

    def body(self, padre):
        self.configure(background=ttk.Style(self).lookup("TFrame", "background"))
        contenido = ttk.Frame(padre, padding=(16, 12))
        contenido.pack(fill="both", expand=True)
        contenido.columnconfigure(1, weight=1)
        ttk.Label(contenido, text=self.referencia, wraplength=450,
                  font=("Arial", 13, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 16)
        )
        self.beneficiario = ttk.Combobox(contenido, state="readonly", width=42, values=[
            f"{registro['nombre']} ({registro['codigo']})" for registro in self.beneficiarios
        ])
        self.anio = ttk.Entry(contenido)
        self.fecha = ttk.Entry(contenido)
        for fila, (etiqueta, entrada) in enumerate((
            (self.etiqueta_beneficiario, self.beneficiario),
            ("Año presupuestario", self.anio),
            ("Fecha de entrega (AAAA-MM-DD)", self.fecha),
        ), 1):
            ttk.Label(contenido, text=etiqueta).grid(row=fila, column=0, sticky="w", pady=4)
            entrada.grid(row=fila, column=1, sticky="ew", padx=8, pady=4)
        return self.beneficiario

    def buttonbox(self):
        acciones = ttk.Frame(self, padding=(24, 0, 24, 16))
        acciones.pack(fill="x")
        ttk.Button(acciones, text="Continuar", command=self.ok).pack(side="right")
        ttk.Button(acciones, text="Cancelar", command=self.cancel,
                   style="Navegacion.TButton").pack(side="right", padx=(0, 8))
        self.bind("<Return>", self.ok)
        self.bind("<Escape>", self.cancel)

    def validate(self):
        indice = self.beneficiario.current()
        anio = self.anio.get().strip()
        fecha = self.fecha.get().strip()
        if indice < 0:
            mensaje = "Seleccioná un beneficiario registrado."
        elif not re.fullmatch(r"[1-9][0-9]{3}", anio):
            mensaje = "Ingresá un año presupuestario de cuatro dígitos."
        else:
            try:
                if date.fromisoformat(fecha).isoformat() == fecha:
                    self.result = {
                        "codigo_beneficiario": self.beneficiarios[indice]["codigo"],
                        "anio": int(anio),
                        "fecha_entrega": fecha,
                    }
                    return True
            except ValueError:
                pass
            mensaje = "Usá una fecha de entrega válida en formato AAAA-MM-DD."
        messagebox.showerror(self.titulo_documento, mensaje, parent=self)
        return False


def cargar_excel(ventana, cliente, tipo, demo):
    ruta = filedialog.askopenfilename(parent=ventana, title=tipo, filetypes=[("Excel", "*.xlsx")])
    if not ruta:
        return
    try:
        documento = leer_referencia_municipal(ruta, tipo)
        metadatos = None
        if documento is not None:
            referencia, tipo_beneficiario = documento
            ruta_beneficiarios, _, nombre_demo, sin_registros = BENEFICIARIOS_MUNICIPALES[tipo_beneficiario]
            if demo:
                beneficiarios = [{"codigo": "DEMO-001", "nombre": nombre_demo}]
            else:
                beneficiarios = cliente.solicitar("GET", ruta_beneficiarios)
            if not isinstance(beneficiarios, list) or any(
                not isinstance(registro, dict)
                or not all(isinstance(registro.get(campo), str) and registro[campo].strip()
                           for campo in ("codigo", "nombre"))
                for registro in beneficiarios
            ):
                raise ValueError("La API devolvió una lista de beneficiarios inválida.")
            if not beneficiarios:
                raise ValueError(sin_registros)
            metadatos = DialogoMunicipal(
                ventana, referencia, beneficiarios, tipo_beneficiario, tipo
            ).result
            if metadatos is None:
                return
        datos = leer_documento(ruta, tipo, metadatos=metadatos)
        resumen = (f"{tipo} · Presupuesto {datos['anio']}\n"
                   f"Período: {datos['periodo']} · Entrega: {datos['fecha_entrega']}\n"
                   f"{datos['tipo_beneficiario']} {datos['codigo_beneficiario']}\n"
                   f"{len(datos['detalle'])} partidas")
        if "monto_solicitado" in datos:
            resumen += f"\nSolicitado: ₡{datos['monto_solicitado']}"
        else:
            resumen += (f"\nOtorgado: ₡{datos['monto_otorgado']} · Aplicado: ₡{datos['monto_aplicado']}"
                        f"\nSaldo sin usar: ₡{datos['saldo_sin_usar']}")
        if demo:
            messagebox.showinfo(tipo, resumen + "\nDocumento válido en modo de prueba.", parent=ventana)
        elif messagebox.askyesno(tipo, resumen + "\n¿Registrar el documento?", parent=ventana):
            cliente.guardar(TIPOS[tipo][1], datos)
            messagebox.showinfo(tipo, "Documento registrado.", parent=ventana)
    except ValueError as error:
        messagebox.showerror(tipo, str(error), parent=ventana)


def agregar_carga_excel(lateral, cliente, demo):
    for tipo in TIPOS:
        ttk.Button(lateral, text=f"Cargar {tipo.lower()}",
                   command=lambda t=tipo: cargar_excel(lateral, cliente, t, demo)
                   ).pack(fill="x", pady=3)
