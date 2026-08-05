from ocr_engines.base import OCRResult

from .base import BankParser


class BNBParser(BankParser):
    # Las etiquetas de este comprobante ("Fecha de la transaccion:", "Se
    # acredito a la cuenta:") llegan hasta ~x=120, así que el corte de
    # columna tiene que ir más a la derecha que el default.
    columna_valor_x = 160

    def coincide(self, resultado: OCRResult) -> bool:
        texto = resultado.texto_completo.lower()
        palabras = set(texto.split())
        return "bnb" in palabras or "banco nacional de bolivia" in texto
