"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: liquidacion.py
Goals........: Validate liquidation amounts and details
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from models.documento_inversion import DocumentoInversion, monto, texto


class Liquidacion(DocumentoInversion):
    coleccion = 'liquidaciones'
    campos_plazo = ('inicio_liquidacion', 'fin_liquidacion')

    def __init__(self, datos):
        super().__init__(datos)
        self.documento['monto_otorgado'] = monto(datos, 'monto_otorgado')
        self.documento['monto_aplicado'] = monto(datos, 'monto_aplicado')
        self.documento['saldo_sin_usar'] = monto(datos, 'saldo_sin_usar', admite_negativo=True)
        detalle = []
        for linea in self.leer_detalle(datos):
            detalle.append({
                'descripcion': texto(linea, 'descripcion'),
                'proveedor': texto(linea, 'proveedor'),
                'factura': texto(linea, 'factura'),
                'monto_requerido': monto(linea, 'monto_requerido'),
                'monto_asignado': monto(linea, 'monto_asignado'),
                'monto_faltante': monto(linea, 'monto_faltante', admite_negativo=True)
            })
        self.documento['detalle'] = detalle
