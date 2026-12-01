import tkinter as tk
from tkinter import messagebox, ttk

from views.campos import convertir, validar_periodos


class Formulario(ttk.Frame):
    def __init__(self, padre, nombre, grupos, guardar, modo_demo):
        super().__init__(padre, padding=16)
        self.guardar = guardar
        self.modo_demo = modo_demo
        self.nombre = nombre
        self.entradas = []

        ttk.Label(self, text=nombre, font=("Arial", 16, "bold")).pack(anchor="w")
        self.pestanas = ttk.Notebook(self)
        self.pestanas.pack(fill="both", expand=True, pady=12)

        for titulo, campos in grupos:
            pagina = ttk.Frame(self.pestanas, padding=12)
            pagina.columnconfigure(1, weight=1)
            self.pestanas.add(pagina, text=titulo)

            for fila, campo in enumerate(campos):
                etiqueta = ttk.Label(pagina, text=campo.etiqueta)
                etiqueta.grid(row=fila, column=0, sticky="w", pady=6)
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
                self.entradas.append((campo, variable, entrada))

        ttk.Button(self, text="Guardar", command=self.enviar).pack(anchor="e")

    def enviar(self):
        datos = {}
        for campo, variable, entrada in self.entradas:
            try:
                datos[campo.clave] = convertir(campo, variable.get())
            except ValueError as exc:
                self.pestanas.select(entrada.master)
                entrada.focus_set()
                messagebox.showerror("Revisá el formulario", str(exc), parent=self)
                return

        try:
            if self.nombre == "Parámetros":
                validar_periodos(datos)
            self.guardar(datos)
        except ValueError as exc:
            messagebox.showerror("No se pudo guardar", str(exc), parent=self)
            return

        if self.modo_demo:
            mensaje = "Registro de prueba validado."
        else:
            mensaje = "Registro guardado correctamente."

        messagebox.showinfo(self.nombre, mensaje, parent=self)
        for _, variable, _ in self.entradas:
            variable.set("")
        self.pestanas.select(0)