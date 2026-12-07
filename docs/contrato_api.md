
# Distribución de fondos

## Cálculo completo

`POST /api/distribucion/calcular` calcula la asignación del período. El
presupuesto se divide por defecto en 50% juntas, 15% hogares y 35%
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
    "codigo": "H-001", "nombre": "Hogar A", "peso_excel": 1.5,
    "periodo_anterior_liquidado": true
  }],
  "instituciones": [{
    "codigo": "I-001", "nombre": "Institución A",
    "periodo_anterior_liquidado": true
  }]
}
```

Las juntas se ponderan por `cantidad_alumnos`. Los hogares se ponderan por
`peso_excel`, `monto_excel` o `puntaje_excel`; ese valor debe venir del Excel
oficial. Las instituciones se reparten equitativamente si no traen `peso` o
`porcentaje`, porque el porcentaje interno no estaba definido en el proyecto.
Los fondos de una categoría sin elegibles se redistribuyen proporcionalmente
entre las asignaciones elegibles restantes. Los montos se redondean a centavos
sin alterar el total.

La respuesta contiene `fondos_por_tipo`, `asignaciones`, `rechazos` con motivos
automáticos y un `resumen`.

## Endpoint provisional compatible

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
La API no persiste los resultados ni crea una interfaz visual; entrega los datos
que una futura pantalla de resultados puede presentar.
