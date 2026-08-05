from pydantic import BaseModel


class Transferencia(BaseModel):
    numero_transferencia: str | None = None
    numero_transaccion: str | None = None
    fecha: str | None = None
    hora: str | None = None
    monto: str | None = None
    nombre_banco: str | None = None
    motivo: str | None = None
    cuenta_origen: str | None = None
    nombre_origen: str | None = None
    cuenta_destino: str | None = None
    nombre_destinatario: str | None = None
