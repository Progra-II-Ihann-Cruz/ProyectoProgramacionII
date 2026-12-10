"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: cliente_api.py
Goals........: Send HTTP requests to Flask and support the demo client
Professor....: Jorge Ruiz (york)
Student......: Jefferson Ortega Gómez
================================================================================================"""

import json
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


class ClienteAPI:
    def __init__(self, url_base):
        self.url_base = url_base.rstrip("/")

    def solicitar(self, metodo, ruta, clave=None, datos=None):
        url = self.url_base + ruta
        if clave is not None:
            url += "/" + quote(str(clave), safe="")

        solicitud = Request(
            url,
            data=(
                json.dumps(datos, ensure_ascii=False).encode("utf-8")
                if datos is not None
                else None
            ),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method=metodo,
        )

        try:
            with urlopen(solicitud, timeout=7) as respuesta:
                if respuesta.status == 204:
                    return None
                return json.load(respuesta)
        except HTTPError as error:
            try:
                with error:
                    detalle = json.load(error)
            except ValueError:
                detalle = {}

            mensaje = None
            if isinstance(detalle, dict):
                mensaje = detalle.get("mensaje") or detalle.get("error")
            elif isinstance(detalle, str):
                mensaje = detalle

            raise ValueError(mensaje or f"La API respondió HTTP {error.code}.") from error
        except (URLError, OSError) as error:
            raise ValueError(
                "No se pudo conectar con la API. Revisá que api.py esté iniciado."
            ) from error
        except ValueError as error:
            raise ValueError("La API devolvió una respuesta inválida.") from error

    def guardar(self, ruta, datos):
        return self.solicitar("POST", ruta, datos=datos)


class ClienteDemo:
    def __init__(self):
        self.registros = {}

    def solicitar(self, metodo, ruta, clave=None, datos=None):
        if metodo == "POST":
            clave = str(datos.get("codigo", datos.get("personeria_juridica", datos.get("anio"))))
            if (ruta, clave) in self.registros:
                raise ValueError("Ya existe un registro con ese identificador.")

            self.registros[ruta, clave] = datos.copy()
            return datos

        identificador = (ruta, str(clave))
        if identificador not in self.registros:
            raise ValueError("No se encontró ese registro.")

        if metodo == "PUT":
            self.registros[identificador] = datos.copy()

        return self.registros[identificador].copy()
