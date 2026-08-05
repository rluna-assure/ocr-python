import sys

from ocr_engines.paddle_engine import PaddleEngine
from parsers.registry import detectar_parser

if __name__ == "__main__":
    ruta_imagen = sys.argv[1] if len(sys.argv) > 1 else "tests/fixtures/ganadero.jpg"

    engine = PaddleEngine()
    resultado = engine.extraer(ruta_imagen)

    parser = detectar_parser(resultado)
    print(f"Parser detectado: {type(parser).__name__}")

    transferencia = parser.extraer_campos(resultado)

    print("Transferencia estructurada:")
    for campo, valor in transferencia.model_dump().items():
        print(f"  {campo}: {valor}")
