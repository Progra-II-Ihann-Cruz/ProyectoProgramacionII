from functools import partial

from controllers.cliente_api import enviar_registro


guardar = partial(enviar_registro, "/api/instituciones")