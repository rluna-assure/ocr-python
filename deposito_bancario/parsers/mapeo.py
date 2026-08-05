import unicodedata

from models import Transferencia

# Etiquetas que aparecen en pantallas/comprobantes pero no son un campo real
# (botones, títulos de pantalla, ruido del status bar en capturas de celular).
RUIDO_CONOCIDO = {"cancelar", "pagar", "aceptar", "confirmar", "continuar", "resumen", "volver"}

# Reglas por palabras clave: cada campo se dispara si TODAS las palabras de al
# menos uno de sus grupos aparecen en la etiqueta normalizada. Se evalúan en
# orden, de más específico a más genérico, y la primera que matchea gana.
REGLAS: list[tuple[str, list[set[str]]]] = [
    ("numero_transferencia", [{"numero", "transferencia"}, {"nro", "transferencia"}]),
    ("numero_transaccion", [{"numero", "transaccion"}, {"bancarizacion"}, {"nro", "operacion"}, {"id", "transaccion"}]),
    ("fecha", [{"fecha"}]),
    ("hora", [{"hora"}]),
    ("cuenta_origen", [{"cuenta", "origen"}]),
    ("nombre_origen", [{"originante"}, {"remitente"}, {"ordenante"}]),
    ("cuenta_destino", [{"cuenta"}]),  # cae acá si no matcheó "cuenta_origen" antes
    ("nombre_destinatario", [{"destinatario"}, {"beneficiario"}, {"titular"}]),
    ("monto", [{"monto"}, {"importe"}, {"suma"}]),
    ("motivo", [{"motivo"}, {"referencia"}, {"concepto"}, {"descripcion"}]),
    ("nombre_banco", [{"banco"}]),
]


def _normalizar(texto: str) -> set[str]:
    sin_acentos = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    limpio = sin_acentos.lower().replace(":", " ").replace(".", " ")
    return set(limpio.split())


def construir_transferencia(pares: dict[str, str]) -> Transferencia:
    transferencia = Transferencia()

    for etiqueta_cruda, valor in pares.items():
        palabras_etiqueta = _normalizar(etiqueta_cruda)

        if palabras_etiqueta & RUIDO_CONOCIDO:
            continue

        for campo, grupos_clave in REGLAS:
            if getattr(transferencia, campo) is not None:
                continue
            if any(grupo.issubset(palabras_etiqueta) for grupo in grupos_clave):
                setattr(transferencia, campo, valor)
                break

    return transferencia
