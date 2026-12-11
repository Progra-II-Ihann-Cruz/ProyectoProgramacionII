# Contrato de la API de Ley Caldera

Con Flask iniciado mediante `python api.py`, la dirección local es
`http://127.0.0.1:5000`. Si Flask usa otro puerto, ajustá la dirección en
Postman o en el cliente. Los GET van sin cuerpo. Para POST y PUT usá
`Content-Type: application/json`.

## Diagnóstico

- `GET /api/estado` comprueba que Flask atiende.
- `GET /api/estado/bd` hace un ping a MongoDB.

## Datos maestros

| Recurso | POST y GET de listado | GET de detalle y PUT |
|---|---|---|
| Juntas | `/api/juntas` | `/api/juntas/<codigo>` |
| Instituciones | `/api/instituciones` | `/api/instituciones/<personeria>` |
| Hogares | `/api/hogares` | `/api/hogares/<personeria>` |
| Parámetros | `/api/parametros` | `/api/parametros/<anio>` |
| Beneficio anual | `/api/beneficios` | `/api/beneficios/<anio>` |

Los listados de juntas, instituciones y hogares devuelven código, nombre y
distrito. El detalle devuelve el documento completo sin `_id`. Para editar,
reenviá los campos del POST con los cambios. El identificador de la URL
debe coincidir con el del cuerpo si se incluye. Las fechas van en
`AAAA-MM-DD` y los años van como números enteros de cuatro dígitos.

### Junta

```json
{
  "codigo": "JUN-DOC-001",
  "nombre": "Junta de prueba",
  "personeria": "3-000-000101",
  "vencimiento": "2028-12-31",
  "distrito": "Puntarenas",
  "ubicacion": "Dirección de prueba",
  "telefonos": ["2000-0001"],
  "correos": ["junta@example.com"],
  "cuentas": [{"banco": "Banco de prueba", "numero_cuenta": "000123"}],
  "director": "Director de prueba",
  "anio_matricula": 2026,
  "cantidad_alumnos": 125
}
```

### Institución

```json
{
  "nombre": "Institución de prueba",
  "personeria_juridica": "3-000-000102",
  "vencimiento_personeria": "2028-12-31",
  "distrito": "Puntarenas",
  "ubicacion": "Dirección de prueba",
  "telefono": "2000-0001",
  "correo": "institucion@example.com",
  "categoria_distribucion": "parque_marino",
  "banco": "Banco de prueba",
  "cuenta_corriente": "000456",
  "descripcion_funciones": "Organiza actividades comunitarias",
  "nombre_presidente": "Presidente de prueba",
  "cedula_presidente": "PRUEBA-01",
  "telefono_presidente": "2000-0002",
  "correo_presidente": "presidente@example.com",
  "nombre_tesorero": "Tesorero de prueba",
  "cedula_tesorero": "PRUEBA-02",
  "telefono_tesorero": "2000-0003",
  "correo_tesorero": "tesorero@example.com"
}
```

`categoria_distribucion` acepta `deportes`, `limpieza_playa`, `imas`, `ccss`,
`bomberos`, `ict`, `catup`, `mopt`, `casa_cultura`, `parque_marino`,
`cruz_roja`, `mantenimiento_vial`, `museo_maritimo`, `biblioteca_cantonal`
u `otra`. Si se omite, se guarda `otra` y la institución participa del
remanente igualitario.

### Hogar

Usá los mismos campos de institución, quitá `descripcion_funciones`,
cambiá el nombre y la personería y agregá estos campos al mismo objeto.

```json
{
  "tipo_poblacion": "Personas adultas mayores",
  "tipo_atencion": "Permanente",
  "puntaje": 4,
  "horario_atencion": "24 horas",
  "poblacion_anual": 35
}
```

La población puede ser `Personas adultas mayores`, `Infantes` o `Ambas`.
La atención puede ser `Temporal`, `Permanente` o `Ambas`. El puntaje va de
1 a 5 y la población anual es un entero no negativo.

### Parámetros

```json
{
  "anio": 2098,
  "inicio_plan": "2097-09-01",
  "fin_plan": "2097-10-31",
  "inicio_liquidacion": "2098-01-01",
  "fin_liquidacion": "2098-01-31"
}
```

Se guarda una configuración por año. Cada cierre debe ser igual o posterior
a su fecha de inicio.

### Beneficio anual

```json
{
  "anio": 2098,
  "monto": "1000000.50"
}
```

Se guarda un beneficio por año. El monto en colones debe ser positivo,
va como texto y admite punto decimal y hasta dos decimales. MongoDB lo
guarda como decimal. Para PUT, el año también se puede tomar solo de la URL.

## Planes de inversión y liquidaciones

| Documento | POST con datos ya extraídos | GET de detalle |
|---|---|---|
| Plan de inversión | `/api/planes-inversion` | `/api/planes-inversion/<tipo>/<anio>/<codigo>` |
| Liquidación | `/api/liquidaciones` | `/api/liquidaciones/<tipo>/<anio>/<codigo>` |

Cada POST recibe JSON con datos ya extraídos. El tipo debe ser `junta`,
`institucion` u `hogar`. Registrá primero el beneficiario en su módulo.
El año identifica el presupuesto, `periodo` conserva el texto que trae el
Excel y `fecha_entrega` indica cuándo se presentó el documento. Se puede
guardar un plan y una liquidación por cada combinación de tipo, código y año.
Los montos se envían y se consultan como texto decimal en colones.

Estos ejemplos usan montos y líneas de los dos Excel de Esparza. El código,
el año indicado y las fechas de entrega son datos para probar el contrato.
Reemplazá el código por el de una junta que exista en tu base. La lectura
del Excel se conectará cuando se integre la carga.

El POST y el GET devuelven `estado_plazo`. Se compara `fecha_entrega` con
el intervalo de planes o liquidaciones configurado en `/api/parametros/<anio>`
para el año del documento. Los dos extremos se incluyen y las fechas de
apertura y cierre pueden caer en un año calendario distinto del presupuestario.

| Estado | Significado |
|---|---|
| `en_plazo` | La fecha de entrega está entre la apertura y el cierre. |
| `fuera_de_plazo` | La fecha está antes de la apertura o después del cierre. |
| `sin_parametros` | Todavía no hay un calendario para el año del documento. |

El POST conserva los documentos fuera de plazo para que la evaluación pueda
explicar el rechazo. El estado se calcula también al consultar, con el
calendario vigente. Este campo describe la fecha de entrega. La decisión
final de elegibilidad se registra por separado.

### Plan de inversión

```json
{
  "tipo_beneficiario": "junta",
  "codigo_beneficiario": "JUN-PRUEBA-001",
  "anio": 2025,
  "periodo": "2024 - 2025",
  "fecha_entrega": "2024-10-01",
  "descripcion": "Mejoramiento del laboratorio de informática",
  "monto_solicitado": "4750000.00",
  "detalle": [
    {"descripcion": "Computadoras de escritorio", "proveedor": "Intelec", "proforma": "Pendiente", "cantidad": 10, "precio_unitario": "350000.00", "subtotal": "3500000.00"},
    {"descripcion": "Escritorios para laboratorio", "proveedor": "Intelec", "proforma": "Pendiente", "cantidad": 10, "precio_unitario": "65000.00", "subtotal": "650000.00"},
    {"descripcion": "Sillas de oficina", "proveedor": "Intelec", "proforma": "Pendiente", "cantidad": 10, "precio_unitario": "35000.00", "subtotal": "350000.00"},
    {"descripcion": "Proyector multimedia", "proveedor": "Intelec", "proforma": "Pendiente", "cantidad": 1, "precio_unitario": "250000.00", "subtotal": "250000.00"}
  ]
}
```

### Liquidación

```json
{
  "tipo_beneficiario": "junta",
  "codigo_beneficiario": "JUN-PRUEBA-001",
  "anio": 2025,
  "periodo": "2024 - 2025",
  "fecha_entrega": "2026-01-15",
  "descripcion": "Liquidación del laboratorio de informática",
  "monto_otorgado": "3000000.00",
  "monto_aplicado": "2950000.00",
  "saldo_sin_usar": "50000.00",
  "detalle": [
    {"descripcion": "Computadoras de escritorio", "proveedor": "Intelec", "factura": "Pendiente", "monto_requerido": "3500000.00", "monto_asignado": "2100000.00", "monto_faltante": "1400000.00"},
    {"descripcion": "Escritorios y sillas de oficina", "proveedor": "Intelec", "factura": "Pendiente", "monto_requerido": "1000000.00", "monto_asignado": "600000.00", "monto_faltante": "400000.00"},
    {"descripcion": "Proyector multimedia", "proveedor": "Intelec", "factura": "Pendiente", "monto_requerido": "250000.00", "monto_asignado": "250000.00", "monto_faltante": "0.00"}
  ]
}
```

Para consultar ambos ejemplos usá `GET /api/planes-inversion/junta/2025/JUN-PRUEBA-001`
y `GET /api/liquidaciones/junta/2025/JUN-PRUEBA-001`. El POST devuelve `201` y
las claves `tipo_beneficiario`, `codigo_beneficiario` y `anio`. Si el
beneficiario no existe, devuelve `404`. Un documento repetido devuelve `409`.

## Resultados de distribución

| Método | Ruta | Operación |
|---|---|---|
| POST | `/api/distribuciones` | Guarda un resultado ya calculado. |
| GET | `/api/distribuciones/<anio>` | Lista los resultados de ese año. |
| GET | `/api/distribuciones/<tipo>/<anio>/<codigo>` | Consulta el resultado de un beneficiario. |

La API guarda la decisión y los montos que recibe del módulo de distribución.
Usa la misma clave de tipo, código y año que los documentos. Se guarda un
resultado por combinación. Un resultado repetido devuelve `409` y un
beneficiario inexistente devuelve `404`.

Ejemplo de un rechazo de prueba:

```json
{
  "tipo_beneficiario": "junta",
  "codigo_beneficiario": "JUN-PRUEBA-001",
  "anio": 2025,
  "elegible": false,
  "monto_solicitado": "4750000.00",
  "monto_otorgado": "0.00",
  "motivos_rechazo": ["El plan fue presentado fuera del plazo"]
}
```

Para un rechazo, enviá al menos un motivo y monto otorgado cero. Si no hay
plan del cual obtener el monto solicitado, ese monto puede ser `null`. Para
un resultado elegible, enviá el monto solicitado y dejá los motivos vacíos.
Los montos se envían y devuelven en texto decimal.

## Respuestas

| Código | Significado |
|---|---|
| `200` | Consulta o edición exitosa. |
| `201` | Registro creado. La respuesta incluye `mensaje` y el identificador del registro. |
| `400` | JSON o datos inválidos. |
| `404` | El código o año consultado no existe. |
| `409` | Ya existe un registro con ese identificador. |
| `503` | MongoDB no está disponible para la operación. |

## Evaluación provisional de distribución

`POST /api/distribucion/evaluar` recibe un objeto con una lista `solicitudes`.
Cada solicitud contiene `codigo`, `nombre` y una lista no vacía `requisitos`;
cada requisito contiene `nombre` y `cumple` (booleano JSON).

```json
{
  "solicitudes": [
    {
      "codigo": "SOL-001",
      "nombre": "Asociación Ejemplo",
      "requisitos": [
        {"nombre": "Documentación completa", "cumple": true},
        {"nombre": "Inscripción vigente", "cumple": true}
      ]
    }
  ]
}
```

La respuesta incluye `resumen`, `elegibilidad` y `rechazos`. Una solicitud es
elegible cuando sus datos están completos y todos sus requisitos tienen
`cumple: true`. Las solicitudes con datos faltantes o requisitos incumplidos se
devuelven en `rechazos`, con una lista de motivos. Estas reglas son provisionales:
no se han definido umbrales ni criterios propios del programa de beneficios.

Este endpoint clasifica los requisitos que recibe y devuelve los motivos. No calcula montos ni guarda resultados. El guardado y la consulta en MongoDB se hacen por separado mediante las rutas de /api/distribuciones.

## Cálculo de distribución en pruebas

`POST /api/distribucion/calcular` recibe el presupuesto y el padrón por JSON.
Devuelve la asignación calculada. La lectura y el guardado en MongoDB quedan
pendientes.

El presupuesto se divide por defecto en 50% juntas, 15% hogares y 35%
instituciones. Los porcentajes pueden enviarse en `porcentajes`, pero siempre
deben sumar 100.

Cada beneficiario requiere `codigo`, `nombre` y una comprobación positiva del
período anterior mediante `periodo_anterior_liquidado: true` o mediante
`liquidacion_anterior: {"estado": "liquidada"}`. También se validan requisitos,
vencimiento y datos propios de la categoría.

```json
{
  "presupuesto": 100000,
  "fecha_evaluacion": "2026-12-07",
  "juntas": [{
    "codigo": "J-001", "nombre": "Junta A", "cantidad_alumnos": 250,
    "vencimiento": "2027-12-31", "periodo_anterior_liquidado": true
  }],
  "hogares": [{
    "codigo": "H-001", "nombre": "Hogar A", "puntaje": 4,
    "tipo_atencion": "Permanente", "poblacion_anual": 35,
    "periodo_anterior_liquidado": true
  }],
  "instituciones": [{
    "codigo": "I-001", "nombre": "Institución A",
    "categoria_distribucion": "parque_marino",
    "periodo_anterior_liquidado": true
  }]
}
```

Las juntas se distribuyen proporcionalmente a `cantidad_alumnos`. En hogares,
la hoja de referencia reserva hasta 3% del fondo por hogar para puntos y otro
3% por hogar para disponibilidad. Del fondo restante se obtiene un monto por
persona atendida. De las reservas se paga el porcentaje de cada hogar y lo que
queda de ambas reservas se reparte por igual entre los hogares elegibles.
El puntaje de 1 a 5 usa 1%, 1,5%, 2%, 2,5% y 3%. La disponibilidad usa
1%, 2% y 3% para `Temporal`, `Permanente` y `Ambas`, respectivamente.
Si la reserva calculada supera el fondo disponible, la API devuelve un error.

Las instituciones usan `categoria_distribucion`. Las cuotas indicadas en el
planteamiento (Deportes 5%, Limpieza de playa 4%, IMAS 2%, CCSS 2%, Bomberos 2%,
ICT 1.5%, CATUP 1.5%, MOPT 1.5%, Casa de Cultura 2%, Parque Marino 10%, Cruz Roja
1%, Mantenimiento vial 10%, Museo Marítimo 2% y Biblioteca Cantonal 1.5%) se
interpretan como porcentajes del fondo institucional del 35%. Suman 46%, por
lo que el remanente del fondo se distribuye en partes iguales entre todas las
instituciones elegibles. Si una categoría fija no tiene beneficiario elegible,
su cuota también pasa al remanente igualitario. Si hay más de una institución
en una categoría fija, comparten su cuota por igual. Las instituciones sin
categoría fija usan `otra`.

Estas reglas consumen exactamente el fondo de cada categoría cuando hay
beneficiarios elegibles. Si una categoría no tiene ninguno, su fondo queda
pendiente en esa categoría; no se traslada a otra clasificación.
`pendiente_por_tipo` y `resumen.pendiente_asignar` muestran esos montos.
`resumen.sobrante_redistribuido` informa el remanente institucional repartido
por igual.

La respuesta contiene `fondos_por_tipo`, `asignaciones`, `rechazos` con motivos
automáticos y un `resumen`.

### Calcular juntas con datos de MongoDB

`POST /api/distribucion/juntas/calcular` consulta los registros guardados y
calcula el 50% del beneficio anual para las juntas. Enviá solo el año
presupuestario en el Body.

```json
{"anio": 2025}
```

La API usa la matrícula registrada, verifica la vigencia de la personería
en la fecha del cálculo y comprueba dos entregas:

- El plan de inversión corresponde al año solicitado. Se coteja con los
  parámetros de ese año.
- La liquidación corresponde al año anterior. Se coteja con los parámetros
  de ese año anterior.

El `200 OK` devuelve `fondo_juntas`, `asignaciones` con el monto solicitado y
el calculado, `rechazos` con sus motivos y `resumen.pendiente_asignar` si
ninguna junta puede recibir el fondo. El cálculo consulta MongoDB en modo
de solo lectura.

`POST /api/distribucion/juntas/guardar` recibe el mismo JSON. Recalcula y
guarda todas las asignaciones y todos los rechazos juntos en
`distribuciones_juntas`, con el año como `_id`. Devuelve `200 OK` e indica
cuántas filas guardó en `resultados_guardados`. Al repetirlo, se actualiza
el reparto calculado de ese año. Si el año ya tiene resultados de juntas
registrados individualmente mediante `POST /api/distribuciones`, responde
`409` y conserva esos registros.

El menú y Postman consultan los resultados calculados con las rutas
`GET /api/distribuciones/<anio>` y
`GET /api/distribuciones/junta/<anio>/<codigo>`.

Hogares e instituciones cuentan con las rutas equivalentes
`POST /api/distribucion/hogar/calcular`, `POST /api/distribucion/hogar/guardar`,
`POST /api/distribucion/institucion/calcular` y
`POST /api/distribucion/institucion/guardar`. Reciben `{"anio": 2025}` y
requieren los parámetros de entrega del año presupuestario y del año anterior.
La ruta de guardado registra juntas todas las asignaciones y rechazos de esa
categoría y año.

| Estado | Caso |
|---|---|
| `400` | El año falta o no es un entero de cuatro dígitos. |
| `404` | Falta el beneficio anual. |
| `409` | Faltan los parámetros del año solicitado o del anterior. |
| `503` | Falló la consulta a MongoDB. |

### Datos de entrada del reparto

`GET /api/distribucion/insumos/<tipo>/<anio>` lee el beneficio y los
parámetros del año, los parámetros del año anterior y el padrón de la
categoría. Cada beneficiario incluye su `plan` del año solicitado y su
`liquidacion_anterior`. Si falta alguno de esos registros, su campo vale
`null`. Las fechas y montos corresponden a lo registrado en MongoDB.

Para hogares se incluyen `puntaje`, `poblacion_anual`, `tipo_atencion`,
`tipo_poblacion` y `horario_atencion`. Para instituciones se incluyen
`descripcion_funciones` y `categoria_distribucion` cuando está registrada.
Las instituciones anteriores a ese campo se calculan como `otra` hasta
que se les asigne una categoría desde el formulario.

### Guardar los resultados de hogares e instituciones

`POST /api/distribuciones/lotes/<tipo>/<anio>` guarda los resultados ya
calculados de una categoría y año. La ruta acepta `hogar` e `institucion`.
Cada fila usa los mismos campos que el registro individual. El tipo y el año
se toman de la URL.

```json
{
  "resultados": [
    {
      "codigo_beneficiario": "3-000-008891",
      "elegible": true,
      "monto_solicitado": "200.00",
      "monto_otorgado": "150.00",
      "motivos_rechazo": []
    }
  ]
}
```

Devuelve `200 OK` con la cantidad de filas guardadas. Repetir el POST
reemplaza el lote completo de esa categoría y año en una sola escritura.
El hogar y la institución guardan sus lotes en `distribuciones_hogares` y
`distribuciones_instituciones`, respectivamente. Los GET de distribución
que usa el menú consultan los lotes y los registros individuales.

Un lote inválido o con códigos repetidos devuelve `400`. Un beneficiario
inexistente en la categoría devuelve `404`. Los registros individuales de
esa categoría y año se conservan con `409`. Para calcular desde los
registros guardados, usá las rutas de cálculo y guardado por categoría.

La colección [Distribución de hogares e instituciones](Distribucion_Hogares_Instituciones.postman_collection.json)
registra datos de prueba, consulta los insumos y guarda montos y rechazos
ficticios para comprobar el flujo de la API y el menú.
