from abc import ABC, abstractmethod

from models import Transferencia
from ocr_engines.base import OCRResult

from .layout import extraer_pares_etiqueta_valor
from .mapeo import construir_transferencia


class BankParser(ABC):
    # Columna (en píxeles) donde empieza la columna de "valor". Depende del
    # ancho de las etiquetas de cada diseño de comprobante, por eso es un
    # atributo de cada parser y no una constante global.
    columna_valor_x: int = 100

    @abstractmethod
    def coincide(self, resultado: OCRResult) -> bool:
        """¿Este resultado de OCR pertenece al layout de este banco?"""

    def extraer_campos(self, resultado: OCRResult) -> Transferencia:
        pares = extraer_pares_etiqueta_valor(resultado.palabras, self.columna_valor_x)
        return construir_transferencia(pares)
