# Reglas de negocio — Proyecto extracción de depósitos bancarios (Bolivia)

Reglas de dominio/negocio acordadas hasta ahora. Ver [arquitectura.md](./arquitectura.md) para el cómo técnico y [conceptos-ocr.md](./conceptos-ocr.md) para el detalle de OCR.

## Forma final del proyecto

El destino final de `deposito_bancario/` es un **servicio REST** (no un script de consola). Esto no cambia las reglas de negocio, pero sí condiciona decisiones de implementación: la lógica de negocio (`pipeline.procesar_comprobante`, parsers, mapeo) debe quedar desacoplada de cualquier entrada/salida de consola (ya lo está: devuelve dataclasses, no imprime resultados de negocio) para poder envolverla en un endpoint sin reescribirla. Pendiente: definir framework (FastAPI/Flask) y forma del endpoint (¿recibe la imagen en el body, una URL, un campo de un formulario?) cuando se llegue a esa etapa.

## Alcance

- V1 soporta comprobantes de depósito **impresos/tipeados**. Comprobantes con campos **manuscritos** (ej. monto escrito a mano) quedan fuera de alcance inicial, ya que requieren HTR (Handwritten Text Recognition), un problema notablemente más difícil (ver [conceptos-ocr.md](./conceptos-ocr.md#el-problema-de-lo-manuscrito)).
- Mercado objetivo: bancos que operan en **Bolivia**. Regla de negocio clave: **cada banco tiene su propio diseño de comprobante**, por lo que el sistema debe soportar múltiples layouts en paralelo, no uno solo (ver [arquitectura.md](./arquitectura.md) — Strategy + Registry por banco).

## Esquema común de datos a extraer

Sin importar el banco/pantalla de origen, todo comprobante procesado se normaliza al mismo esquema. **Actualizado el 2026-08-05** tras la primera prueba con un comprobante real — ver [models.py](../deposito_bancario/models.py) (clase `Transferencia`):

| Campo | Descripción |
|---|---|
| `numero_transferencia` | Número de transferencia. Solo aparece en el comprobante **final** (post-pago), no en pantallas de confirmación previas al pago. |
| `numero_transaccion` | Número de transacción/operación. Mismo caso que el anterior. |
| `monto` | Monto de la operación. |
| `nombre_banco` | Nombre del banco involucrado. |
| `motivo` | Motivo/descripción/concepto de la transferencia. |
| `cuenta_origen` | Cuenta de origen, si el comprobante la muestra. |
| `nombre_origen` | Nombre del titular de la cuenta de origen (remitente), si el comprobante lo muestra. |
| `cuenta_destino` | Cuenta destino de la transferencia. |
| `nombre_destinatario` | Nombre del titular de la cuenta destino. |

Ningún campo es estrictamente obligatorio a nivel de extracción: si no está presente en la imagen (ej. pantallas de confirmación que aún no muestran número de transacción), el campo queda en `None` en vez de inventarse un valor — ver nota en "Pendiente" sobre qué hacer con campos faltantes.

**Nota de ambigüedad conocida:** cuando el comprobante es una **pantalla de confirmación de pago** (con botones "Cancelar"/"Pagar" visibles) en vez de el comprobante final ya completado, típicamente solo muestra los datos del **destino** (banco, cuenta, titular) agrupados bajo un encabezado tipo "Destino" — no hay datos de origen porque se asume que es la cuenta de quien está logueado en la app. La lógica actual ([parsers/mapeo.py](../deposito_bancario/parsers/mapeo.py)) todavía no distingue "Cuenta"/"Titular" de origen vs. destino usando el contexto de sección (ej. bajo qué encabezado aparece cada fila) — por ahora asume que son del destinatario, que es el caso observado en la primera prueba real. Esto habrá que revisarlo cuando aparezca un comprobante que muestre ambos (origen y destino) en la misma imagen.

## Reglas de identificación del banco

- El banco se identifica automáticamente a partir del contenido del comprobante (texto reconocido por OCR), no lo indica el usuario manualmente.
- Si el comprobante no coincide con ningún banco registrado en el sistema, se aplica un **parser genérico best-effort** en vez de fallar — el sistema siempre debe devolver el mejor resultado posible, no un error duro.
- El orden en que se registran los parsers de banco define la prioridad de coincidencia (relevante si dos bancos comparten palabras clave en el texto, ej. ambos mencionan "Bolivia").

## Extensibilidad (regla de negocio, no solo técnica)

- Incorporar el soporte de un banco nuevo debe ser una operación aislada: **no debe requerir modificar la lógica de otros bancos ya soportados ni el flujo general**. Esto es una restricción de negocio explícita porque se espera ir sumando bancos de forma incremental a medida que el proyecto crece.

## Pendiente de definir (abierto, no asumir)

Estas son preguntas de negocio que todavía no se han resuelto en la conversación y deberían confirmarse antes de implementar reglas de validación estrictas:

- **Lista definitiva de bancos** a soportar en la primera versión (ej. ¿arrancamos con BNB y Banco Unión, o con otros?).
- **Manejo de comprobantes manuscritos**: ¿quedan completamente fuera de alcance, o se degrada a revisión manual?
- **Moneda(s) soportada(s)**: ¿solo bolivianos (Bs./BOB), o también depósitos en USD?
- **Formato exacto de fecha y validaciones de monto/cuenta** por banco (los ejemplos en [arquitectura.md](./arquitectura.md) usan reglas provisionales, ej. cuenta con mínimo 6 dígitos, que hay que confirmar contra comprobantes reales).
- **Qué hacer cuando un campo obligatorio no se puede extraer**: ¿marcar el registro como error, pedir revisión manual, guardar parcial y avisar?
