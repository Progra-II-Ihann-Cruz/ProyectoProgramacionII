import re
from datetime import date
from tkinter import filedialog, messagebox, simpledialog, ttk

from services.carga_excel import TIPOS, leer_documento, leer_referencia_municipal


class DialogoMunicipal(simpledialog.Dialog):
    def __init__(self, padre, referencia, instituciones):
        self.referencia = referencia
        self.instituciones = instituciones
        super().__init__(padre.winfo_toplevel(), "Datos del documento")

    def body(self, padre):
        ttk.Label(padre, text=f"Excel: {self.referencia}", wraplength=420).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=8, pady=8
        )
        self.institucion = ttk.Combobox(padre, state="readonly", width=43, values=[
            f"{registro['nombre']} ({registro['codigo']})" for registro in self.instituciones
        ])
        self.anio = ttk.Entry(padre)
        self.fecha = ttk.Entry(padre)
        for fila, (etiqueta, entrada) in enumerate((
            ("Institución registrada", self.institucion),
            ("Año presupuestario", self.anio),
            ("Fecha de entrega (AAAA-MM-DD)", self.fecha),
        ), 1):
            ttk.Label(padre, text=etiqueta).grid(row=fila, column=0, sticky="w", padx=8, pady=4)
            entrada.grid(row=fila, column=1, sticky="ew", padx=8, pady=4)
        return self.institucion

    def validate(self):
        indice = self.institucion.current()
        anio = self.anio.get().strip()
        fecha = self.fecha.get().strip()
        if indice < 0:
            mensaje = "Seleccioná la institución registrada."
        elif not re.fullmatch(r"[1-9][0-9]{3}", anio):
            mensaje = "Ingresá un año presupuestario de cuatro dígitos."
        else:
            try:
                if date.fromisoformat(fecha).isoformat() == fecha:
                    self.result = {
                        "codigo_beneficiario": self.instituciones[indice]["codigo"],
                        "anio": int(anio),
                        "fecha_entrega": fecha,
                    }
                    return True
            except ValueError:
                pass
            mensaje = "Usá una fecha de entrega válida en formato AAAA-MM-DD."
        messagebox.showerror("Datos del documento", mensaje, parent=self)
        return False


def cargar_excel(ventana, cliente, tipo, demo):
    ruta = filedialog.askopenfilename(parent=ventana, title=tipo, filetypes=[("Excel", "*.xlsx")])
    if not ruta:
        return
    try:
        referencia = leer_referencia_municipal(ruta, tipo)
        metadatos = None
        if referencia is not None:
            instituciones = (
                [{"codigo": "3-000-000001", "nombre": "Institución de prueba"}]
                if demo else cliente.solicitar("GET", "/api/instituciones")
            )
            if not isinstance(instituciones, list) or any(
                not isinstance(registro, dict)
                or not all(isinstance(registro.get(campo), str) and registro[campo].strip()
                           for campo in ("codigo", "nombre"))
                for registro in instituciones
            ):
                raise ValueError("La API devolvió una lista de instituciones inválida.")
            if not instituciones:
                raise ValueError("Registrá primero la institución en el menú.")
            metadatos = DialogoMunicipal(ventana, referencia, instituciones).result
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
