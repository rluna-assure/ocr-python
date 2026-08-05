import os
import shutil
import tempfile

from fastapi import FastAPI, File, Query, UploadFile
from fastapi.responses import JSONResponse

from ocr_engines.paddle_engine import PaddleEngine
from parsers.llm_parser import validar_con_ia_vision
from pipeline import EstadoLectura, leer_comprobante

app = FastAPI(title="OCR Depósitos Bancarios - Bolivia")

# Un solo motor para todo el proceso: cargar los modelos de PaddleOCR tiene
# costo, no queremos hacerlo en cada request.
_engine = PaddleEngine()


@app.get("/salud")
def salud():
    return {"estado": "ok"}


@app.post("/comprobantes/procesar")
async def procesar_comprobante(
    archivo: UploadFile = File(...),
    intento: int = Query(1, ge=1, description="Número de intento de captura para este comprobante (lo controla el cliente)."),
    max_intentos: int = Query(2, ge=1, description="Reintentos permitidos antes de escalar a IA de visión."),
):
    sufijo = os.path.splitext(archivo.filename or "")[1] or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=sufijo) as tmp:
        shutil.copyfileobj(archivo.file, tmp)
        ruta_temporal = tmp.name

    try:
        lectura = leer_comprobante(ruta_temporal, _engine)

        if lectura.estado == EstadoLectura.NO_ES_COMPROBANTE:
            return JSONResponse(
                status_code=422,
                content={"estado": "rechazado", "motivo": "La imagen no parece ser un comprobante de pago."},
            )

        if lectura.estado == EstadoLectura.OK:
            return {
                "estado": "ok",
                "banco_detectado": lectura.banco_detectado,
                "transferencia": lectura.transferencia.model_dump(),
            }

        # BAJA_CALIDAD: acá NO hay cámara del lado del servidor para
        # reintentar solo — el reintento es responsabilidad del cliente
        # (volver a tomar la foto y reenviar con `intento` incrementado).
        if intento < max_intentos:
            return JSONResponse(
                status_code=422,
                content={
                    "estado": "reintentar",
                    "motivo": f"No se pudo leer bien la imagen (intento {intento}/{max_intentos}). Volvé a tomar la foto con mejor luz/enfoque y reenviá con intento={intento + 1}.",
                },
            )

        try:
            transferencia = validar_con_ia_vision(ruta_temporal)
            return {
                "estado": "ok_con_ia",
                "transferencia": transferencia.model_dump() if transferencia else None,
            }
        except NotImplementedError as error:
            return JSONResponse(status_code=503, content={"estado": "error", "motivo": str(error)})
    finally:
        os.remove(ruta_temporal)
