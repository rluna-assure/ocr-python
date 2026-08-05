from paddleocr import PaddleOCR

from .base import OCREngine, OCRResult, Palabra


class PaddleEngine(OCREngine):
    def __init__(self, lang: str = "es"):
        self._ocr = PaddleOCR(lang=lang, use_angle_cls=True, show_log=False)

    def extraer(self, ruta_imagen: str) -> OCRResult:
        resultado = self._ocr.ocr(ruta_imagen)
        palabras = [
            Palabra(texto=texto, bbox=self._bbox_a_rect(bbox), confianza=confianza)
            for bbox, (texto, confianza) in (resultado[0] or [])
        ]
        return OCRResult(
            texto_completo=" ".join(p.texto for p in palabras),
            palabras=palabras,
        )

    @staticmethod
    def _bbox_a_rect(bbox) -> tuple[int, int, int, int]:
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        return (int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys)))
