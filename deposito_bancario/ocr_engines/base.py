from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class Palabra:
    texto: str
    bbox: tuple[int, int, int, int]  # x1, y1, x2, y2
    confianza: float


@dataclass
class OCRResult:
    texto_completo: str
    palabras: list[Palabra]


class OCREngine(ABC):
    @abstractmethod
    def extraer(self, ruta_imagen: str) -> OCRResult:
        ...
