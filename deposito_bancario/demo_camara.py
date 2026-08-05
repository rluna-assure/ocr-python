from capturar import capturar_foto
from ocr_engines.paddle_engine import PaddleEngine

if __name__ == "__main__":
    ruta_foto = capturar_foto("tests/fixtures/comprobante_capturado.png")

    engine = PaddleEngine()
    resultado = engine.extraer(ruta_foto)

    print()
    print("Texto completo:", resultado.texto_completo)
    print()
    for palabra in resultado.palabras:
        print(f"  {palabra.texto!r}  bbox={palabra.bbox}  confianza={palabra.confianza:.4f}")
