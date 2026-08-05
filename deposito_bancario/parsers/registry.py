from ocr_engines.base import OCRResult

from .banco_ganadero import BancoGanaderoParser
from .base import BankParser
from .bnb import BNBParser


class ParserGenerico(BankParser):
    """Fallback cuando ningún banco registrado coincide: mejor esfuerzo con
    el corte de columna por defecto, en vez de fallar por completo."""

    columna_valor_x = 100

    def coincide(self, resultado: OCRResult) -> bool:
        return True


# Orden = prioridad de coincidencia.
PARSERS_REGISTRADOS: list[BankParser] = [BNBParser(), BancoGanaderoParser()]
PARSER_FALLBACK = ParserGenerico()


def detectar_parser(resultado: OCRResult) -> BankParser:
    for parser in PARSERS_REGISTRADOS:
        if parser.coincide(resultado):
            return parser
    return PARSER_FALLBACK
