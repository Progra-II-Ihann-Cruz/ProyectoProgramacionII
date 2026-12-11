# Pruebas del menú de Ley Caldera

## Prueba final de las tres categorías

Con MongoDB activo, iniciá `python api.py` y en otra terminal ejecutá
`python -m views.menu --api http://127.0.0.1:5000`. Usá el puerto que muestra
Flask.

1. Importá [Prueba_Final.postman_collection.json](Prueba_Final.postman_collection.json)
   y ejecutá solo la carpeta **Preparación**. Esto deja listos los registros,
   plazos, planes y liquidaciones de prueba. El reparto usa el año `2077`.
2. En el menú entrá a **Distribución**, escribí `2077`, elegí **Juntas**,
   presioná **Ejecutar reparto** y confirmá. Repetí con **Hogares** e
   **Instituciones**.
3. Elegí **Todos** y presioná **Consultar**. Verificá las filas de la tabla.
   Seleccioná la junta C para ver el motivo de rechazo por plan fuera de plazo.
   Si hay otros beneficiarios en tu base, pueden aparecer con sus propios rechazos.

| Beneficiario | Código | Otorgado |
|---|---|---:|
| Junta A | `JUN-FINAL-2077-A` | ₡125,00 |
| Junta B | `JUN-FINAL-2077-B` | ₡375,00 |
| Junta C | `JUN-FINAL-2077-C` | ₡0,00 |
| Hogar A | `3-000-007771` | ₡39,75 |
| Hogar B | `3-000-007772` | ₡110,25 |
| Institución A | `3-000-007773` | ₡183,75 |
| Institución B | `3-000-007774` | ₡166,25 |

El total otorgado debe ser ₡1.000. Podés volver a guardar una categoría y
consultar de nuevo para verificar que cada beneficiario salga una sola vez.
Después, en **Resumen de liquidación**, elegí **Instituciones**, año `2076`
y código `3-000-007773`. Debe mostrar ₡100 otorgados, ₡90 aplicados y
₡10 sin usar.

Para repetir la importación de Excel desde el menú, seguí
[los casos de prueba de Federick](pruebas/hogar/LEEME.txt) para hogar y
[la guía de carga](carga_excel.md) para los originales del Liceo de Esparza
y Casa de la Cultura.

Esta guía trae datos ficticios para probar **Guardar, Buscar y Modificar**
en los cinco formularios y consultar **Distribución** y **Resumen de
liquidación**. Copiá cada valor en su campo. El menú prepara el JSON y lo
envía a Flask.

## Abrir el menú

Encendé MongoDB en Docker. Desde la raíz del proyecto y con el entorno
virtual activo, abrí dos terminales.

Si acabás de actualizar el proyecto, instalá las dependencias, incluida
`openpyxl`, antes de abrir el menú:

```powershell
python -m pip install -r requirements.txt
```

**Terminal 1:** iniciá Flask y mantené la terminal abierta.

```powershell
python api.py
```

**Terminal 2:** abrí el menú con la dirección base de Flask.

```powershell
python -m views.menu --api http://127.0.0.1:5000
```

Si Flask indica otro puerto, usalo en el segundo comando. La opción
`--api` lleva la dirección base, sin agregarle `/api/juntas` ni otra ruta.
Para confirmar la conexión desde Postman, hacé un GET sin Body a
`http://127.0.0.1:5000/api/estado/bd`. Debe devolver `200 OK`.

Para practicar con datos temporales en el menú, ejecutá
`python -m views.menu --demo`. Para comprobar MongoDB usá el modo `--api`.

## 1. Juntas

| Pestaña | Campo | Valor para copiar |
|---|---|---|
| Entidad | Código | `JUN-GUI-001` |
| Entidad | Nombre de la entidad | `Junta de prueba GUI` |
| Entidad | Número de personería jurídica | `3-000-009951` |
| Entidad | Vence la personería | `2028-12-31` |
| Entidad | Distrito | `Puntarenas` |
| Entidad | Ubicación | `Dirección de prueba` |
| Contacto | Teléfonos separados por comas | `2000-0001` |
| Contacto | Correos separados por comas | `junta@example.com` |
| Dirección | Nombre del director | `Director de prueba` |
| Matrícula | Año de matrícula | `2026` |
| Matrícula | Cantidad de alumnos | `125` |

En **Cuenta corriente**, pegá todo esto en el único campo de cuentas:

```text
Banco de prueba | 000123
```

**Buscá por** `JUN-GUI-001`. **Modificá** la cantidad de alumnos a
`150` y buscá otra vez para confirmar.

## 2. Instituciones

| Pestaña | Campo | Valor para copiar |
|---|---|---|
| Entidad | Número de personería jurídica | `3-000-009952` |
| Entidad | Nombre de la entidad | `Institución de prueba GUI` |
| Entidad | Vence la personería | `2028-12-31` |
| Entidad | Distrito | `Puntarenas` |
| Entidad | Ubicación | `Dirección de prueba` |
| Entidad | Teléfono de contacto | `2000-0001` |
| Entidad | Correo de contacto | `institucion@example.com` |
| Cuenta corriente | Banco | `Banco de prueba` |
| Cuenta corriente | Número de cuenta corriente | `000456` |
| Presidente | Nombre completo | `Presidente de prueba` |
| Presidente | Número de identificación | `PRUEBA-01` |
| Presidente | Teléfono | `2000-0002` |
| Presidente | Correo electrónico | `presidente@example.com` |
| Tesorero | Nombre completo | `Tesorero de prueba` |
| Tesorero | Número de identificación | `PRUEBA-02` |
| Tesorero | Teléfono | `2000-0003` |
| Tesorero | Correo electrónico | `tesorero@example.com` |
| Funciones | Descripción de funciones | `Organiza actividades comunitarias` |

**Buscá por** `3-000-009952`. Confirmá que se cargue toda la directiva.
**Modificá** la descripción a `Organiza talleres de informática` y
buscá otra vez. La descripción debe cambiar y la directiva debe mantenerse.

## 3. Hogares

| Pestaña | Campo | Valor para copiar o seleccionar |
|---|---|---|
| Entidad | Número de personería jurídica | `3-000-009953` |
| Entidad | Nombre de la entidad | `Hogar de prueba GUI` |
| Entidad | Vence la personería | `2028-12-31` |
| Entidad | Distrito | `Puntarenas` |
| Entidad | Ubicación | `Dirección de prueba` |
| Entidad | Teléfono de contacto | `2000-0001` |
| Entidad | Correo de contacto | `hogar@example.com` |
| Cuenta corriente | Banco | `Banco de prueba` |
| Cuenta corriente | Número de cuenta corriente | `000789` |
| Presidente | Nombre completo | `Presidente de prueba` |
| Presidente | Número de identificación | `PRUEBA-01` |
| Presidente | Teléfono | `2000-0002` |
| Presidente | Correo electrónico | `presidente@example.com` |
| Tesorero | Nombre completo | `Tesorero de prueba` |
| Tesorero | Número de identificación | `PRUEBA-02` |
| Tesorero | Teléfono | `2000-0003` |
| Tesorero | Correo electrónico | `tesorero@example.com` |
| Atención | Población que atiende | `Personas adultas mayores` |
| Atención | Tipo de atención | `Permanente` |
| Atención | Puntaje de atención | `4` |
| Atención | Horario de atención | `24 horas` |
| Atención | Personas atendidas en el año | `35` |

**Buscá por** `3-000-009953`. **Modificá** la población anual a `45`
y confirmá que el puntaje siga en `4`.

## 4. Parámetros

| Pestaña | Campo | Valor para copiar |
|---|---|---|
| Año | Año presupuestario | `2091` |
| Plan de inversión | Inicio de recepción | `2090-10-01` |
| Plan de inversión | Fecha límite | `2090-10-31` |
| Informe de liquidación | Inicio de recepción | `2092-01-01` |
| Informe de liquidación | Fecha límite | `2092-01-31` |

**Buscá por** `2091`. **Modificá** el cierre del plan a `2090-11-05` y
confirmá que las fechas de liquidación sigan iguales.

## 5. Beneficio anual

| Pestaña | Campo | Valor para copiar |
|---|---|---|
| Fondo INCOP | Año presupuestario | `2091` |
| Fondo INCOP | Monto en colones | `1000000,50` |

**Buscá por** `2091`. **Modificá** el monto a `1200000,75`. Al buscar
otra vez, el menú debe mostrar `1200000.75`. El punto es el formato que
devuelve la API.

## 6. Distribución

Abrí **Distribución**, elegí el tipo **Juntas**, escribí el año indicado
y presioná **Consultar**. Estos son los resultados ficticios que probamos:

| Año | Código | Solicitado | Otorgado | Estado |
|---|---|---:|---:|---|
| `2095` | `JUN-FASE2-001` | ₡700.000,00 | ₡700.000,00 | Elegible |
| `2095` | `JUN-MENU-001` | ₡250.000,00 | ₡200.000,00 | Elegible |
| `2096` | `JUN-PRUEBA-001` | Sin dato | ₡0,00 | Rechazado |

En `2096`, seleccioná la fila rechazada. Debajo de la tabla debería
aparecer el motivo: **Prueba: no se presentó un plan de inversión**.

La pantalla consulta `GET /api/distribuciones/2095` o
`GET /api/distribuciones/2096`. Los registros de esta prueba son resultados
ya preparados y guardados en MongoDB.

## 7. Resumen de liquidación

Abrí **Resumen de liquidación**, poné **Año presupuestario** `2095` y
**Tipo de beneficiario** `Juntas`. Copiá uno de estos códigos en el campo
**Código** y presioná **Consultar**:

| Código | Solicitado | Otorgado | Aplicado | Sin usar |
|---|---:|---:|---:|---:|
| `JUN-FASE2-001` | ₡700.000,00 | ₡700.000,00 | ₡680.000,00 | ₡20.000,00 |
| `JUN-MENU-001` | ₡250.000,00 | ₡200.000,00 | ₡180.000,00 | ₡20.000,00 |

El solicitado viene del plan. Los otros tres montos vienen de la
liquidación. Por ejemplo, para `JUN-MENU-001` el menú usa
`GET /api/planes-inversion/junta/2095/JUN-MENU-001` y
`GET /api/liquidaciones/junta/2095/JUN-MENU-001`.

Estos registros viven en la base de pruebas donde se hicieron los ejemplos.
Si usás una base nueva, guardá primero el beneficiario y los documentos
correspondientes siguiendo el [contrato de la API](contrato_api.md).

## Secuencia y rutas para verificar

Para probar el reparto de juntas con datos guardados en MongoDB, importá
[`Distribucion_Juntas.postman_collection.json`](Distribucion_Juntas.postman_collection.json)
y ejecutá la colección completa en orden. Con el año predeterminado
`2087`, abrí **Distribución**, seleccioná **Juntas** e ingresá `2087`.
Buscá estas filas entre los resultados:

| Código | Solicitado | Otorgado | Resultado |
|---|---:|---:|---|
| `JUN-REPARTO-2087-A` | ₡500 | ₡125 | Elegible |
| `JUN-REPARTO-2087-B` | ₡500 | ₡375 | Elegible |
| `JUN-REPARTO-2087-C` | ₡500 | ₡0 | Rechazado por plan fuera de plazo |

Seleccioná la fila C para ver el motivo. En Compass, el reparto completo
está en `distribuciones_juntas` con `_id: 2087`. Para comprobar
la liquidación de la prueba por pantalla, abrí **Resumen de liquidación**
para `2086` con el código de una de las juntas. Ese año tiene un informe de
prueba con ₡100 otorgados y aplicados y ₡0 sin usar.

1. Completá el formulario y presioná **Guardar**. El menú manda un POST
   y debe pasar a **Editando**.
2. Presioná **Limpiar**, escribí solo el identificador del ejemplo y
   presioná **Buscar**. El menú manda un GET de detalle.
3. Cambiá el valor indicado y presioná **Modificar**. El menú manda un PUT.
4. Volvé a limpiar y buscar. Confirmá que la edición quedó guardada.

| Formulario | POST para guardar | GET o PUT por identificador |
|---|---|---|
| Juntas | `/api/juntas` | `/api/juntas/JUN-GUI-001` |
| Instituciones | `/api/instituciones` | `/api/instituciones/3-000-009952` |
| Hogares | `/api/hogares` | `/api/hogares/3-000-009953` |
| Parámetros | `/api/parametros` | `/api/parametros/2091` |
| Beneficio anual | `/api/beneficios` | `/api/beneficios/2091` |

Si repetís la prueba desde **Guardar**, elegí códigos, personerías y años
que todavía no existan. Usá esos mismos identificadores para buscar.
Para probar directamente en Postman, consultá el
[contrato de la API](contrato_api.md).
