from ocr_engines.base import OCRResult

from .base import BankParser


class BancoGanaderoParser(BankParser):
    columna_valor_x = 100

    def coincide(self, resultado: OCRResult) -> bool:
        return "ganadero" in resultado.texto_completo.lower()
