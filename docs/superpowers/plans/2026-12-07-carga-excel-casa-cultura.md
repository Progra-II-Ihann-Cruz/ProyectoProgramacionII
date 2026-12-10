# Carga Excel de Casa de la Cultura Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Importar los dos Excel originales desde el menú de Ley Caldera.

**Architecture:** Reutilizar el lector y la vista existentes. Leer formatos municipales reconocidos en el servicio, completar los metadatos en la vista y validar con los modelos que ya usa la API antes de enviar.

**Tech Stack:** Python, openpyxl, Tkinter, Flask, MongoDB.

**Spec:** [Carga de los Excel de Casa de la Cultura](../specs/2026-12-07-carga-excel-casa-cultura-design.md)

## Restricciones

- Mantener la compatibilidad con `Datos` / `Detalle` y no cambiar el contrato de la API.
- No modificar ni subir los Excel originales, ni importar la distribución de hogares.
- No inferir la fecha de entrega ni el año presupuestario a partir del período.
- No escribir en MongoDB sin confirmación explícita; la prueba real se hace en una base de prueba.

## Casos de revisión

- Libro de hogares o tipo de archivo incorrecto: mensaje claro y ningún POST.
- Fórmulas sin valor almacenado: calcular los derivados conocidos a partir de los importes base; rechazar importes base ilegibles.
- `Ins-001` distinto del código de la API: usar el código de la institución seleccionada.
- Fecha inválida o cancelación: no guardar nada.
- Error de la API: mostrar el mensaje sin anunciar éxito.

## Ejecución en `Federick`

La rama aún tenía el cliente HTTP limitado a POST; se agregó una consulta GET para reutilizar `/api/instituciones` sin tocar el servidor. Las instrucciones de prueba se agregaron a `docs/carga_excel.md`, que ya existía en la rama. Se verificaron ambos archivos originales desde la carga Tkinter, pasando por Flask por HTTP, con MongoDB Community 8.0.38 en la base local `ley_caldera_pruebas`. Los POST devolvieron `201`, los GET devolvieron `200` y se cotejaron las partidas y los importes.

### 1. Leer los Excel originales

**Archivos:** `services/carga_excel.py`, `tests/test_carga_excel.py`.

- [x] Escribir pruebas con libros sintéticos del formato municipal: verificar 4 partidas y `Decimal("3196169")` para el plan; 3 partidas, `Decimal("1678500")` aplicados y `Decimal("0")` de saldo para la liquidación. Cubrir período intacto, fórmula sin caché, libro equivocado, importe ilegible y compatibilidad con la plantilla.
- [x] Ejecutar `python -m unittest discover -s tests` y constatar que las pruebas del formato municipal fallan antes del cambio.
- [x] Extender `leer_documento(ruta, tipo, *, metadatos=None)` para devolver el mismo diccionario que consume la API; pedir metadatos en los originales, validar con el modelo correspondiente y mantener la llamada existente para la plantilla. Exponer `leer_referencia_municipal(ruta, tipo)` para reconocer el formato y obtener su código antes de abrir el diálogo; devolver `None` para la plantilla.
- [x] Repetir la suite y comprobar los resultados también con los originales del escritorio, sin copiar los archivos al repositorio.

### 2. Completar la carga desde Tkinter

**Archivos:** `views/carga_excel.py`, `controllers/cliente_api.py`, `tests/test_vista_carga_excel.py`, `docs/carga_excel.md`.

- [x] Probar `cargar_excel(ventana, cliente, tipo, demo)` con diálogos y cliente simulados: confirmar ruta y código de institución correctos; comprobar que no se guarda al cancelar, en demo ni con fecha inválida, y que un error del cliente no muestra éxito.
- [x] Ejecutar `python -m unittest discover -s tests` y constatar el fallo de las pruebas nuevas.
- [x] Conectar los originales al diálogo de código/año/fecha. Usar `GET /api/instituciones` para la selección real; mostrar `Ins-001` como referencia y permitir un código ficticio en demo. Mostrar período, institución, partidas e importes antes del POST.
- [x] Documentar los pasos de carga y las consultas GET de comprobación, dejando la planilla de hogares como referencia separada.
- [x] Con Flask y MongoDB de prueba disponibles, repetir el alta desde el menú y cotejar los GET con los originales.
