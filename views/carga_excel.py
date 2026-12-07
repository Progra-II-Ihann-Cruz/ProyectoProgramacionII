from tkinter import filedialog, messagebox, ttk

from services.carga_excel import TIPOS, leer_documento


def cargar_excel(ventana, cliente, tipo, demo):
    ruta = filedialog.askopenfilename(
        parent=ventana,
        title=tipo,
        filetypes=[("Excel", "*.xlsx")],
    )
    if not ruta:
        return

    try:
        datos = leer_documento(ruta, tipo)
        resumen = (
            f"{tipo} · {datos['anio']}\n"
            f"{datos['tipo_beneficiario']} {datos['codigo_beneficiario']}\n"
            f"{len(datos['detalle'])} líneas"
        )

        if demo:
            messagebox.showinfo(
                tipo,
                resumen + "\nDocumento válido en modo de prueba.",
                parent=ventana,
            )
        elif messagebox.askyesno(
            tipo,
            resumen + "\n¿Registrar el documento?",
            parent=ventana,
        ):
            cliente.guardar(TIPOS[tipo][1], datos)
            messagebox.showinfo(tipo, "Documento registrado.", parent=ventana)

    except ValueError as error:
        messagebox.showerror(tipo, str(error), parent=ventana)


def agregar_carga_excel(lateral, cliente, demo):
    for tipo in TIPOS:
        ttk.Button(
            lateral,
            text=f"Cargar {tipo.lower()}",
            command=lambda t=tipo: cargar_excel(lateral, cliente, t, demo),
        ).pack(fill="x", pady=3)