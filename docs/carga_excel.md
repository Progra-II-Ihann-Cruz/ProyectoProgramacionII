# Carga de documentos Excel

Instalá las dependencias con `python -m pip install -r requirements.txt` y abrí el menú con `python -m views.menu`. Para practicar sin servidor, usá `python -m views.menu --demo`.

## Originales de Casa de la Cultura

1. Para guardar, copiá [`.env.example`](../.env.example) a `.env` y completá el puerto, el usuario y la contraseña de tu MongoDB de prueba. Iniciá `python api.py` y registrá primero la institución con su personería jurídica. El menú usa `CALDERA_API` del entorno o `http://127.0.0.1:5000` por defecto. No subas el `.env` real al repositorio.
2. En **Cargar plan de inversión**, elegí `Plan_Inversión_Casa_Cultura_2022-2023 (2).xlsx`. En **Cargar liquidación**, elegí `Informe_Liquidación_Casa_Cultura_2022-2023 (1).xlsx`.
3. Seleccioná la institución registrada e ingresá el año presupuestario y la fecha de entrega de cada documento. El período `2022 - 2023` se conserva del Excel y `Ins-001` solo se muestra como referencia.
4. Revisá el resumen y confirmá. En `--demo` elegí **Institución de prueba**: solo se valida, no se guarda.

| Documento | Partidas | Importes esperados |
|---|---:|---|
| Plan | 4 | ₡3.196.169 solicitados |
| Liquidación | 3 | ₡1.678.500 otorgados y aplicados; ₡0 sin usar |

Después de guardar, consultá `GET /api/planes-inversion/institucion/<anio>/<personeria>` y `GET /api/liquidaciones/institucion/<anio>/<personeria>` para cotejar los importes y el `detalle`. Usá el año y la personería seleccionados en el menú.

El lector abre los originales en modo de solo lectura. Calcula los subtotales, faltantes, montos aplicados y saldo a partir de los valores base, y los coteja con los resultados que Excel guardó en el libro cuando están disponibles.

## Originales del Liceo de Esparza

Abrí `Plan_Liceo_Esparza.xlsx` o `Liquidacion_Liceo_Esparza.xlsx` con el botón correspondiente. El código `Jun-001` identifica el tipo junta y el diálogo muestra **Junta registrada**. Elegí la junta que registraste en el menú. Para una prueba del período `2024 - 2025`, usá el año presupuestario `2025` y las fechas de entrega `2024-10-01` para el plan y `2026-01-15` para la liquidación. Revisá el resumen y confirmá el guardado.

| Documento | Partidas | Importes esperados |
|---|---:|---|
| Plan | 4 | ₡4.750.000 solicitados |
| Liquidación | 3 | ₡3.000.000 otorgados, ₡2.950.000 aplicados y ₡50.000 sin usar |

En **Resumen de liquidación**, seleccioná **Juntas**, ingresá `2025` y el código de la junta registrada. Los documentos municipales usan el prefijo `Jun-` para juntas y `Ins-` para instituciones. Para otros códigos está disponible la plantilla **Datos** y **Detalle**.

## Plantilla opcional

La plantilla sigue disponible para documentos en otro formato. En la hoja **Datos** escribí un campo por fila desde A1, sin encabezado. La columna A contiene el nombre exacto del campo y B su valor. Ambos documentos requieren tipo_beneficiario, codigo_beneficiario, anio, periodo, fecha_entrega y descripcion. Usá texto para los códigos y un año presupuestario entero. La fecha puede ser una fecha de Excel o texto AAAA-MM-DD.

| Documento | Campos adicionales en Datos | Encabezados de la fila 1 en Detalle |
|---|---|---|
| Plan de inversión | monto_solicitado | descripcion, proveedor, proforma, cantidad, precio_unitario, subtotal |
| Liquidación | monto_otorgado, monto_aplicado, saldo_sin_usar | descripcion, proveedor, factura, monto_requerido, monto_asignado, monto_faltante |

En **Detalle** escribí una línea por fila desde la segunda. Ingresá los importes como números o texto decimal con punto y hasta dos decimales. Usá valores en las celdas importadas. Podés copiar el resultado de una fórmula con Pegado especial → Valores en una copia del libro. El archivo seleccionado se abre en modo de solo lectura.

Los botones de carga validan el documento y muestran el beneficiario, el año y el número de líneas. Al confirmar se envía al servidor configurado en CALDERA_API. Los ejemplos completos están en [el contrato de la API](contrato_api.md).
