"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: beneficiario.py
Goals........: Define the shared properties of beneficiaries
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

class Beneficiario:
    # Constructor
    def __init__(self, codigo, nombre, personeria, vencimiento,
                 distrito, ubicacion, telefonos, correos, cuentas):
        self._codigo = codigo
        self._nombre = nombre
        self._personeria = personeria
        self._vencimiento = vencimiento
        self._distrito = distrito
        self._ubicacion = ubicacion
        self._telefonos = telefonos
        self._correos = correos
        self._cuentas = cuentas

    # Propiedades
    @property
    def codigo(self):
        return self._codigo

    @codigo.setter
    def codigo(self, codigo):
        self._codigo = codigo

    @property
    def nombre(self):
        return self._nombre

    @nombre.setter
    def nombre(self, nombre):
        self._nombre = nombre

    @property
    def personeria(self):
        return self._personeria

    @personeria.setter
    def personeria(self, personeria):
        self._personeria = personeria

    @property
    def vencimiento(self):
        return self._vencimiento

    @vencimiento.setter
    def vencimiento(self, vencimiento):
        self._vencimiento = vencimiento

    @property
    def distrito(self):
        return self._distrito

    @distrito.setter
    def distrito(self, distrito):
        self._distrito = distrito

    @property
    def ubicacion(self):
        return self._ubicacion

    @ubicacion.setter
    def ubicacion(self, ubicacion):
        self._ubicacion = ubicacion

    @property
    def telefonos(self):
        return self._telefonos

    @telefonos.setter
    def telefonos(self, telefonos):
        self._telefonos = telefonos

    @property
    def correos(self):
        return self._correos

    @correos.setter
    def correos(self, correos):
        self._correos = correos

    @property
    def cuentas(self):
        return self._cuentas

    @cuentas.setter
    def cuentas(self, cuentas):
        self._cuentas = cuentas
