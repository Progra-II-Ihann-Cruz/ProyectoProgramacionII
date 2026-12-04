# Carga de documentos Excel

Instalá las dependencias con `python -m pip install -r requirements.txt` y abrí el menú con `python -m views.menu`. Para practicar sin servidor, usá `python -m views.menu --demo`.

El formato provisional usa un libro .xlsx por documento. En la hoja **Datos** escribí un campo por fila desde A1, sin encabezado. La columna A contiene el nombre exacto del campo y B su valor. Ambos documentos requieren tipo_beneficiario, codigo_beneficiario, anio, periodo, fecha_entrega y descripcion. Usá texto para los códigos y un año presupuestario entero. La fecha puede ser una fecha de Excel o texto AAAA-MM-DD.

| Documento | Campos adicionales en Datos | Encabezados de la fila 1 en Detalle |
|---|---|---|
| Plan de inversión | monto_solicitado | descripcion, proveedor, proforma, cantidad, precio_unitario, subtotal |
| Liquidación | monto_otorgado, monto_aplicado, saldo_sin_usar | descripcion, proveedor, factura, monto_requerido, monto_asignado, monto_faltante |

En **Detalle** escribí una línea por fila desde la segunda. Ingresá los importes como números o texto decimal con punto y hasta dos decimales. Usá valores en las celdas importadas. Podés copiar el resultado de una fórmula con Pegado especial → Valores en una copia del libro. El archivo seleccionado se abre en modo de solo lectura.

Los botones de carga validan el documento y muestran el beneficiario, el año y el número de líneas. Al confirmar se envía al servidor configurado en CALDERA_API. Los ejemplos completos están en [el contrato de la API](contrato_api.md).
