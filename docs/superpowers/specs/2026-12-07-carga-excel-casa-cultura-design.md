# Carga de los Excel de Casa de la Cultura

El menú debe importar el plan y la liquidación originales de Casa de la Cultura y enviarlos a la API existente, sin modificar los Excel. La distribución de hogares se usa solo como referencia del módulo de distribución; no se importa ni se cambia ese módulo.

## Enfoque acordado

Se reutilizan los botones actuales y se agrega soporte para el formato municipal sin quitar la plantilla `Datos` / `Detalle`. Convertir los originales a mano a esa plantilla evitaría cambios al lector, pero no cumpliría con cargarlos directamente desde el menú.

Para los originales, el menú conserva el período `2022 - 2023`, solicita año presupuestario y fecha de entrega, y permite elegir una institución registrada. El código `Ins-001` del Excel se muestra como referencia, no se envía como personería jurídica.

La importación muestra un resumen antes de enviar. El modo demo valida sin guardar. En la base de prueba, se verifica el plan (`4` partidas, `₡3.196.169` solicitados) y la liquidación (`3` partidas, `₡1.678.500` aplicados, `₡0` de saldo) consultando ambos documentos tras guardarlos.
