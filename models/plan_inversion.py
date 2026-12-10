"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: plan_inversion.py
Goals........: Validate requested amounts and investment plan details
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from models.documento_inversion import DocumentoInversion, monto, texto


class PlanInversion(DocumentoInversion):
    coleccion = 'planes_inversion'
    campos_plazo = ('inicio_plan', 'fin_plan')

    def __init__(self, datos):
        super().__init__(datos)
        self.documento['monto_solicitado'] = monto(datos, 'monto_solicitado')
        detalle = []
        for linea in self.leer_detalle(datos):
            cantidad = linea.get('cantidad')
            if type(cantidad) is not int or not 0 < cantidad < 2**63:
                raise ValueError('La cantidad de cada línea debe ser un entero positivo válido.')
            detalle.append({
                'descripcion': texto(linea, 'descripcion'),
                'proveedor': texto(linea, 'proveedor'),
                'proforma': texto(linea, 'proforma'),
                'cantidad': cantidad,
                'precio_unitario': monto(linea, 'precio_unitario'),
                'subtotal': monto(linea, 'subtotal')
            })
        self.documento['detalle'] = detalle
