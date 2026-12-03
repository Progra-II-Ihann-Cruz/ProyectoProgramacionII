import tkinter as tk
from tkinter import messagebox, ttk

from controllers.cliente_api import ClienteDemo
from views.campos import convertir, mostrar_valor, validar_periodos


class Formulario(ttk.Frame):
    def __init__(self, padre, nombre, grupos, guardar, modo_demo):
        super().__init__(padre, padding=16)
        self.nombre = nombre
        self.enviar_api = guardar
        self.demo = ClienteDemo() if modo_demo else None
        self.clave_cargada = None
        self.entradas = []

        ttk.Label(self, text=nombre, font=("Arial", 16, "bold")).pack(anchor="w")
        self.pestanas = ttk.Notebook(self)
        self.pestanas.pack(fill="both", expand=True, pady=12)

        for titulo, campos in grupos:
            pagina = ttk.Frame(self.pestanas, padding=12)
            pagina.columnconfigure(1, weight=1)
            self.pestanas.add(pagina, text=titulo)

            for fila, campo in enumerate(campos):
                ttk.Label(pagina, text=campo.etiqueta).grid(
                    row=fila, column=0, sticky="w", pady=6
                )

                variable = tk.StringVar(master=pagina)
                if campo.opciones:
                    entrada = ttk.Combobox(
                        pagina,
                        textvariable=variable,
                        values=campo.opciones,
                        state="readonly",
                    )
                else:
                    entrada = ttk.Entry(pagina, textvariable=variable)

                entrada.grid(row=fila, column=1, sticky="ew", padx=(12, 0))
                entrada.bind("<Return>", self.avanzar)
                entrada.bind("<KP_Enter>", self.avanzar)
                self.entradas.append((campo, variable, entrada))

                if campo.clave == "cuentas":
                    ttk.Label(
                        pagina,
                        text="Ejemplo   Banco Nacional | 00123, BCR | 00456",
                    ).grid(row=fila + 1, column=1, sticky="w", padx=(12, 0))

        acciones = ttk.Frame(self)
        acciones.pack(fill="x")

        ttk.Button(acciones, text="Buscar", command=self.buscar).pack(
            side="left", padx=(0, 6)
        )
        ttk.Button(acciones, text="Limpiar", command=self.limpiar).pack(side="left")

        self.boton_guardar = ttk.Button(
            acciones, text="Guardar", command=self.guardar
        )
        self.boton_guardar.pack(side="right")

        self.boton_modificar = ttk.Button(
            acciones, text="Modificar", command=self.modificar
        )
        self.boton_modificar.pack(side="right", padx=6)

        self.boton_eliminar = ttk.Button(
            acciones, text="Eliminar", command=self.eliminar
        )
        self.boton_eliminar.pack(side="right")

        self.marcar_cargado(None)

    def enfocar(self, entrada):
        self.pestanas.select(entrada.master)
        self.after_idle(entrada.focus_set)

    def avanzar(self, evento):
        for indice, (_, _, entrada) in enumerate(self.entradas):
            if entrada == evento.widget:
                if indice + 1 < len(self.entradas):
                    self.enfocar(self.entradas[indice + 1][2])
                else:
                    boton = (
                        self.boton_guardar
                        if self.clave_cargada is None
                        else self.boton_modificar
                    )
                    boton.focus_set()
                break

        return "break"

    def marcar_cargado(self, clave):
        self.clave_cargada = clave
        cargado = clave is not None

        self.entradas[0][2].configure(state="readonly" if cargado else "normal")
        self.boton_guardar.configure(state="disabled" if cargado else "normal")
        self.boton_modificar.configure(state="normal" if cargado else "disabled")
        self.boton_eliminar.configure(state="normal" if cargado else "disabled")

    def leer_datos(self):
        datos = {}
        for campo, variable, entrada in self.entradas:
            try:
                datos[campo.clave] = convertir(campo, variable.get())
            except ValueError:
                self.enfocar(entrada)
                raise

        if self.nombre == "Parámetros":
            validar_periodos(datos)

        return datos

    def solicitar(self, metodo, clave=None, datos=None):
        if self.demo is not None:
            return self.demo.solicitar(metodo, self.nombre, clave, datos)

        return self.enviar_api(datos, metodo=metodo, clave=clave)

    def buscar(self):
        campo, variable, entrada = self.entradas[0]
        try:
            clave = convertir(campo, variable.get())
            registro = self.solicitar("GET", clave)
            if not isinstance(registro, dict):
                raise ValueError("La API devolvió un registro inválido.")
        except ValueError as error:
            self.enfocar(entrada)
            messagebox.showerror("Buscar", str(error), parent=self)
            return

        for campo, variable, _ in self.entradas:
            variable.set(mostrar_valor(campo, registro.get(campo.clave)))

        self.marcar_cargado(clave)
        self.enfocar(self.entradas[1][2])

    def guardar(self):
        self.enviar("POST", "Registro guardado.")

    def modificar(self):
        if self.clave_cargada is not None:
            self.enviar("PUT", "Registro actualizado.")

    def enviar(self, metodo, mensaje):
        try:
            datos = self.leer_datos()
            self.solicitar(metodo, self.clave_cargada, datos)
        except ValueError as error:
            messagebox.showerror(self.nombre, str(error), parent=self)
            return

        self.marcar_cargado(datos[self.entradas[0][0].clave])
        messagebox.showinfo(self.nombre, mensaje, parent=self)

    def eliminar(self):
        clave = self.clave_cargada
        if clave is None:
            return

        confirmar = messagebox.askyesno(
            "Eliminar registro",
            f"¿Querés eliminar el registro {clave}?",
            parent=self,
        )
        if not confirmar:
            return

        try:
            self.solicitar("DELETE", clave)
        except ValueError as error:
            messagebox.showerror("Eliminar", str(error), parent=self)
            return

        self.limpiar()
        messagebox.showinfo(self.nombre, "Registro eliminado.", parent=self)

    def limpiar(self):
        self.marcar_cargado(None)
        for _, variable, _ in self.entradas:
            variable.set("")

        self.enfocar(self.entradas[0][2])