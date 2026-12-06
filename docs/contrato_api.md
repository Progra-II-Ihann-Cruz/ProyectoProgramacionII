
# Evaluación provisional de distribución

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
