from ocr_engines.paddle_engine import PaddleEngine

if __name__ == "__main__":
    engine = PaddleEngine()
    resultado = engine.extraer("tests/fixtures/bnb.png")

    print("Texto completo:", resultado.texto_completo)
    print()
    for palabra in resultado.palabras:
        print(f"  {palabra.texto!r}  bbox={palabra.bbox}  confianza={palabra.confianza:.4f}")
