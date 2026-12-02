import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ClienteAPI:
    def __init__(self, url_base):
        self.url_base = url_base.rstrip("/")

    def guardar(self, ruta, datos):
        solicitud = Request(
            self.url_base + ruta,
            data=json.dumps(datos, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(solicitud, timeout=5) as respuesta:
                tipo = respuesta.headers.get_content_type()
                if respuesta.status != 204 and tipo != "application/json" and not tipo.endswith("+json"):
                    raise ValueError("La ruta respondió con un formato distinto a JSON.")
                cuerpo = respuesta.read()
        except HTTPError as exc:
            with exc:
                detalle = self._mensaje_error(exc.read())
            raise ValueError(detalle or f"La API respondió HTTP {exc.code}.") from exc
        except (URLError, OSError) as exc:
            raise ValueError(
                "No se pudo conectar con la API. Revisá la dirección y el servidor."
            ) from exc

        if cuerpo:
            try:
                resultado = json.loads(cuerpo)
            except ValueError as exc:
                raise ValueError("La API devolvió un JSON inválido.") from exc

            if isinstance(resultado, dict) and resultado.get("error"):
                raise ValueError(str(resultado["error"]))

    @staticmethod
    def _mensaje_error(cuerpo):
        try:
            respuesta = json.loads(cuerpo)
        except ValueError:
            return None

        if isinstance(respuesta, dict):
            return respuesta.get("error") or respuesta.get("mensaje") or respuesta.get("message")

        return respuesta if isinstance(respuesta, str) else None