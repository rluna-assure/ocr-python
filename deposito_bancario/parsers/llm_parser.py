from models import Transferencia


def validar_con_ia_vision(ruta_imagen: str) -> Transferencia | None:
    """
    Fallback de última instancia: manda la imagen a un LLM con visión
    (Claude/GPT-4V/Gemini) para que intente extraer los campos cuando el
    OCR local no pudo, ni siquiera después de reintentar la captura.

    Todavía NO implementado: requiere configurar una API key (ver
    docs/decisiones.md, sección "Prototipo de fallback con IA"). El resto
    del pipeline (pipeline.py) ya está preparado para llamarla — conectar
    el cliente real de la API elegida es el único paso que falta.
    """
    raise NotImplementedError(
        "Falta configurar una API key de un modelo con visión para habilitar "
        "este fallback. Ver docs/arquitectura.md, sección del LLM como parser."
    )
