from ocr_engines.base import OCRResult

# Palabras típicas de un comprobante bancario/de pago. No hace falta que
# matcheen todas, con una sola presente ya descartamos que sea una imagen
# completamente ajena (ej. una foto random en vez de un comprobante).
PALABRAS_COMPROBANTE = {
    "banco", "cuenta", "monto", "transferencia", "deposito", "transaccion",
    "comprobante", "titular", "destinatario", "originante", "importe", "pago",
}


def parece_comprobante(resultado: OCRResult) -> bool:
    texto = resultado.texto_completo.lower()
    return any(palabra_clave in texto for palabra_clave in PALABRAS_COMPROBANTE)


def calidad_ocr_aceptable(
    resultado: OCRResult, minimo_palabras: int = 3, confianza_minima: float = 0.5
) -> bool:
    """
    Señal barata de "esta lectura de OCR es confiable": pocas palabras
    detectadas o confianza promedio baja suele indicar imagen borrosa, mal
    iluminada, o mal encuadrada.
    """
    if len(resultado.palabras) < minimo_palabras:
        return False
    promedio = sum(p.confianza for p in resultado.palabras) / len(resultado.palabras)
    return promedio >= confianza_minima
