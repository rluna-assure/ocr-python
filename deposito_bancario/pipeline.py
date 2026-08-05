from dataclasses import dataclass
from enum import Enum

from models import Transferencia
from ocr_engines.base import OCREngine
from parsers.registry import detectar_parser
from parsers.validacion import calidad_ocr_aceptable, parece_comprobante


class EstadoLectura(str, Enum):
    OK = "ok"
    NO_ES_COMPROBANTE = "no_es_comprobante"
    BAJA_CALIDAD = "baja_calidad"


@dataclass
class LecturaComprobante:
    estado: EstadoLectura
    transferencia: Transferencia | None = None
    banco_detectado: str | None = None


def leer_comprobante(ruta_imagen: str, engine: OCREngine) -> LecturaComprobante:
    """
    Evaluación central, sin decidir qué hacer si algo sale mal (eso depende
    de si esto corre en CLI con cámara local o como servicio REST sin
    cámara) — ver `procesar_comprobante_cli` y `api.py`.
    """
    resultado_ocr = engine.extraer(ruta_imagen)

    if not parece_comprobante(resultado_ocr):
        return LecturaComprobante(estado=EstadoLectura.NO_ES_COMPROBANTE)

    if not calidad_ocr_aceptable(resultado_ocr):
        return LecturaComprobante(estado=EstadoLectura.BAJA_CALIDAD)

    parser = detectar_parser(resultado_ocr)
    transferencia = parser.extraer_campos(resultado_ocr)
    return LecturaComprobante(
        estado=EstadoLectura.OK,
        transferencia=transferencia,
        banco_detectado=type(parser).__name__,
    )


@dataclass
class ResultadoProcesamiento:
    exito: bool
    transferencia: Transferencia | None = None
    motivo: str | None = None


def procesar_comprobante_cli(
    ruta_imagen: str, engine: OCREngine, maximo_reintentos: int = 1
) -> ResultadoProcesamiento:
    """Uso local/CLI: si la calidad es baja, reintenta pidiendo una nueva
    foto por cámara (tiene sentido acá porque hay un usuario físicamente
    presente frente a la cámara; en el servicio REST esto NO aplica)."""
    from capturar import capturar_foto
    from parsers.llm_parser import validar_con_ia_vision

    intento = 0
    ruta_actual = ruta_imagen

    while True:
        lectura = leer_comprobante(ruta_actual, engine)

        if lectura.estado == EstadoLectura.NO_ES_COMPROBANTE:
            return ResultadoProcesamiento(
                exito=False, motivo="La imagen no parece ser un comprobante de pago."
            )

        if lectura.estado == EstadoLectura.OK:
            return ResultadoProcesamiento(exito=True, transferencia=lectura.transferencia)

        if intento >= maximo_reintentos:
            break

        intento += 1
        print(f"No se pudo leer bien la imagen (intento {intento}/{maximo_reintentos}). Repitiendo captura...")
        ruta_actual = capturar_foto(f"tests/fixtures/reintento_{intento}.png")

    print("Se agotaron los reintentos de captura. Escalando a validación con IA de visión...")
    try:
        transferencia = validar_con_ia_vision(ruta_actual)
        return ResultadoProcesamiento(exito=transferencia is not None, transferencia=transferencia)
    except NotImplementedError as error:
        return ResultadoProcesamiento(exito=False, motivo=str(error))
