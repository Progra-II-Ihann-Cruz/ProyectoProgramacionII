"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: validacion.py
Goals........: Share request validation for institutions and care homes
Professor....: Jorge Ruiz (york)
Student......: Ihann Cruz Rosales
================================================================================================"""

from datetime import date


def preparar_entidad_con_directiva(datos, campos_extra):
    campos = (
        'nombre', 'personeria_juridica', 'vencimiento_personeria',
        'distrito', 'ubicacion', 'telefono', 'correo', 'banco',
        'cuenta_corriente',
        'nombre_presidente', 'cedula_presidente', 'telefono_presidente', 'correo_presidente',
        'nombre_tesorero', 'cedula_tesorero', 'telefono_tesorero', 'correo_tesorero'
    ) + campos_extra
    for campo in campos:
        valor = datos.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f'El campo {campo} requiere texto.')
        datos[campo] = valor.strip()

    vencimiento = datos['vencimiento_personeria']
    try:
        if date.fromisoformat(vencimiento).isoformat() != vencimiento:
            raise ValueError('Formato de fecha incorrecto')
    except ValueError:
        raise ValueError('Usá AAAA-MM-DD para el vencimiento.')

    directiva = {}
    for cargo in ('presidente', 'tesorero'):
        directiva[cargo] = {
            'nombre': datos[f'nombre_{cargo}'],
            'cedula': datos[f'cedula_{cargo}'],
            'telefono': datos[f'telefono_{cargo}'],
            'correo': datos[f'correo_{cargo}']
        }

    return {
        'nombre': datos['nombre'],
        'personeria': datos['personeria_juridica'],
        'vencimiento': vencimiento,
        'distrito': datos['distrito'],
        'ubicacion': datos['ubicacion'],
        'telefonos': [datos['telefono']],
        'correos': [datos['correo']],
        'cuentas': [{'banco': datos['banco'], 'numero_cuenta': datos['cuenta_corriente']}],
        'presidente': directiva['presidente'],
        'tesorero': directiva['tesorero']
    }
