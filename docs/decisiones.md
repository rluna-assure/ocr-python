# Decisiones y notas del proyecto OCR

Este archivo documenta las decisiones y discusiones del proyecto a medida que avanzamos.

## 2026-08-04 — Elección del proyecto inicial

**Pregunta:** ¿Qué es más fácil como primer proyecto, reconocer frutas (frutillas) o extraer info de un depósito bancario?

**Análisis:**
- Reconocer frutas (frutillas) **no es OCR**, es *clasificación de imágenes* (CNN / transfer learning con librerías como TensorFlow/Keras o PyTorch). Suele ser rápido de tener funcionando de punta a punta como primer proyecto.
- Extraer info de un depósito bancario **sí es OCR real** (lectura de texto), usando herramientas como Tesseract o EasyOCR.
  - Si el comprobante está **impreso/tipeado**: relativamente fácil, buenos resultados rápido.
  - Si tiene **campos manuscritos** (montos escritos a mano): mucho más difícil, ya que el reconocimiento de escritura a mano es un problema bastante más duro que el texto impreso.

**Decisión:** Se harán **ambos** proyectos:
1. Clasificación de imágenes (frutillas) usando CNN.
2. Extracción de información de un depósito bancario usando OCR.

**Próximo paso:** Entender los conceptos base de cada técnica antes de escribir código. Ver:
- [conceptos-cnn.md](./conceptos-cnn.md)
- [conceptos-ocr.md](./conceptos-ocr.md)

## 2026-08-04 — Arquitectura para escalar OCR y reglas de negocio

**Contexto:** El motor OCR inicial es Tesseract, pero debe poder migrarse a PaddleOCR más adelante. Además, en Bolivia cada banco tiene un diseño de comprobante distinto, así que el sistema debe soportar múltiples layouts.

**Decisión:** Usar **Strategy Pattern** en dos ejes independientes (motor OCR, y parser por banco) más un **Registry** para elegir el parser correcto según el banco detectado. Detalle completo en [arquitectura.md](./arquitectura.md).

Las reglas de negocio (qué campos se extraen, cómo se identifica el banco, qué pasa si no hay match, qué queda fuera de alcance) se documentan por separado en [business.md](./business.md), para no mezclar decisiones de dominio con decisiones técnicas.

## 2026-08-04 — Opción de usar un LLM/IA como parser

**Pregunta:** ¿Qué otras opciones hay además de OCR + reglas por banco? ¿Mandar a una IA?

**Decisión:** Se documenta el uso de un LLM multimodal como una implementación más de `BankParser` (mismo patrón, ver [arquitectura.md](./arquitectura.md#opción-adicional-usar-un-llm-ia-en-vez-dedemás-de-reglas-por-banco)), pero **no como reemplazo total** de los parsers por regex, por riesgo de alucinación en datos financieros. Recomendación: reglas por banco como camino principal, LLM como fallback para bancos no reconocidos, con validación cruzada antes de confiar en el dato.

**Pendiente:** Aún no se decide si el proyecto realmente incorporará esta opción o se queda solo con reglas por banco — queda como alternativa documentada.

## 2026-08-04 — Costo y límites de escalamiento

**Pregunta:** ¿Cuál opción es más barata y permite escalar la app sin que un proveedor de IA la limite?

**Decisión:** La estrategia principal debe ser **self-hosted** (Tesseract o PaddleOCR): costo marginal $0 por comprobante y sin rate limits de terceros — el techo de escala lo define el propio hardware, no la política de precios/cuotas de un proveedor. Las APIs en la nube y los LLMs cobran por documento/token y tienen rate limits externos, por lo que quedan como opción secundaria/fallback, no como camino principal. Detalle en [arquitectura.md](./arquitectura.md#comparativa-de-costo-y-límites-al-escalar).

## 2026-08-04 — Modelos de IA livianos para el fallback

**Pregunta:** ¿Qué IAs livianas y que permitan procesamiento recomendás para escalabilidad?

**Decisión:** Entre los motores OCR, Tesseract es el más liviano (sin GPU) y PaddleOCR tiene variantes "mobile" livianas con mejor precisión. Para el fallback tipo LLM, en vez de usar una API en la nube (que reintroduce costo por request y rate limits), se recomienda auto-hospedar un modelo de visión-lenguaje liviano: **Florence-2**, **Moondream2**, **SmolVLM** o **Qwen2.5-VL 3B**. Esto mantiene el modelo de costo $0/sin límites externos decidido antes, sumando flexibilidad de IA. Detalle en [arquitectura.md](./arquitectura.md#modelos-livianos-que-se-pueden-auto-hospedar-sin-depender-de-una-api-en-la-nube).

## 2026-08-05 — Prueba real: ¿es más fácil PaddleOCR?

**Pregunta:** ¿Es más fácil hacer el proyecto con PaddleOCR (en vez de Tesseract)?

**Prueba realizada:** Se instaló y ejecutó PaddleOCR en un entorno virtual aislado en esta máquina (macOS Intel, Python 3.13) y se comparó contra Tesseract con la misma imagen de prueba.

**Resultado:**
- PaddleOCR falló dos veces: la versión más reciente (3.7.0) instala pero rompe al ejecutar inferencia (bug interno de compatibilidad con `paddlepaddle` 3.0.0); la versión anterior (2.7.3) ni siquiera importa porque depende de `imghdr`, eliminado de Python en la 3.13.
- Tesseract se instaló con `brew install tesseract` en ~15s y extrajo el texto correctamente al primer intento.

**Decisión:** Se confirma y refuerza la recomendación previa: **arrancar con Tesseract**. PaddleOCR queda como posible migración futura, pero requeriría antes resolver el problema de versión de Python (instalar Python 3.11/3.12 aparte) — no es la opción más fácil hoy en este entorno. Detalle técnico en [conceptos-ocr.md](./conceptos-ocr.md#paddleocr).

## 2026-08-05 — PaddleOCR arreglado y corriendo dentro del proyecto

**Pedido:** Arreglar PaddleOCR y hacerlo correr dentro del proyecto (no en un entorno de prueba descartable).

**Causa raíz identificada:**
1. `paddleocr` 3.7.0 (la más nueva) + `paddlepaddle` 3.0.0 tiene un bug interno en el nuevo motor de inferencia PIR de Paddle en esta plataforma (macOS x86_64), que rompe al ejecutar cualquier predicción.
2. `paddleocr` 2.7.3 (versión anterior, sin ese bug) depende del módulo `imghdr`, eliminado de la librería estándar de Python en la versión 3.13 (la que trae el sistema).
3. Al instalar la combinación anterior con una versión de Python compatible, apareció un tercer problema: conflicto de ABI entre `numpy` 2.x (instalado por defecto) y `opencv-python` 4.6.0.66 (dependencia de `paddleocr` 2.7.3, compilada contra `numpy` 1.x).

**Solución aplicada:**
- Se instaló Python 3.11 vía Homebrew (`brew install python@3.11`), exclusivo para este subproyecto.
- Se creó el subproyecto `deposito_bancario/` con su propio entorno virtual (`.venv`) usando Python 3.11.
- Se fijaron las versiones compatibles entre sí en [deposito_bancario/requirements.txt](../deposito_bancario/requirements.txt): `paddlepaddle==2.6.2`, `paddleocr==2.7.3`, `numpy==1.26.4`, `opencv-python==4.6.0.66`, `opencv-contrib-python==4.6.0.66`.
- Se verificó una instalación 100% limpia (`rm -rf .venv` + recrear + `pip install -r requirements.txt`) para confirmar que es reproducible sin pasos manuales adicionales.

**Resultado:** PaddleOCR corre correctamente dentro del proyecto. Se implementó `PaddleEngine` en [deposito_bancario/ocr_engines/paddle_engine.py](../deposito_bancario/ocr_engines/paddle_engine.py) (siguiendo el diseño ya documentado en [arquitectura.md](./arquitectura.md)) y se probó con [deposito_bancario/demo_paddleocr.py](../deposito_bancario/demo_paddleocr.py) sobre una imagen de prueba, extrayendo el texto con >98% de confianza.

**Nota:** el bug del motor PIR en `paddleocr`/`paddlepaddle` más recientes (punto 1) sigue sin resolverse — la solución fue anclar versiones anteriores, no arreglar la última versión. Si en el futuro se actualiza `paddlepaddle`/`paddleocr`, conviene volver a probar antes de asumir que sigue funcionando.

## 2026-08-05 — Captura por cámara

**Pedido:** Poder usar la cámara para sacar una foto y capturar comprobantes de pago reales, en vez de solo procesar imágenes ya guardadas.

**Implementación:** Se agregó [deposito_bancario/capturar.py](../deposito_bancario/capturar.py) usando `cv2.VideoCapture` (ya disponible vía la dependencia de OpenCV que trae PaddleOCR, sin librerías nuevas). Función `capturar_foto()`: abre la cámara, descarta los primeros frames (para que la webcam ajuste foco/exposición), hace una cuenta regresiva de 3 segundos en consola para dar tiempo a posicionar el comprobante, y guarda la foto. Se agregó [deposito_bancario/demo_camara.py](../deposito_bancario/demo_camara.py) que encadena captura + `PaddleEngine.extraer()` en un solo flujo.

**Decisión de diseño:** No se ejecutó la captura de cámara de forma autónoma durante el desarrollo — solo se verificó que el código importa correctamente y que `cv2.VideoCapture` está disponible. Razón: sin una vista previa en vivo no hay forma de saber si el comprobante está bien posicionado frente a la cámara en el momento del disparo, así que el script está pensado para que lo corra el usuario directamente, sosteniendo el comprobante en el momento de la cuenta regresiva.

**Pendiente/nota para el usuario:** en macOS, la app desde la que se corra el script (Terminal/iTerm/VS Code) necesita permiso de Cámara habilitado en Ajustes del Sistema → Privacidad y Seguridad → Cámara, o `cv2.VideoCapture` fallará al abrir el dispositivo.

## 2026-08-05 — Primera prueba con comprobante real y extracción de campos estructurados

**Contexto:** El usuario probó `demo_paddleocr.py` con una imagen real (`tests/fixtures/ganadero.jpg`, una captura de pantalla de la app de Banco Ganadero) en vez de la imagen de prueba sintética. El OCR extrajo el texto correctamente (alta confianza en casi todas las palabras), pero como una lista plana de fragmentos de texto con posición — sin agrupar etiqueta+valor, no se "entendía" como datos estructurados.

**Implementación:**
- [deposito_bancario/parsers/layout.py](../deposito_bancario/parsers/layout.py): agrupa palabras por fila (según posición Y) y las empareja en etiqueta/valor según la columna X (layout de 2 columnas: etiquetas a la izquierda, valores a la derecha). Esto es la primera implementación real de la estrategia "posición en el layout" descrita en [arquitectura.md](./arquitectura.md).
- [deposito_bancario/models.py](../deposito_bancario/models.py): se definió `Transferencia`, el esquema de datos de negocio (ver campos actualizados en [business.md](./business.md#esquema-común-de-datos-a-extraer)), a pedido explícito del usuario: `numero_transferencia`, `numero_transaccion`, `monto`, `nombre_banco`, `motivo`, `cuenta_origen`, `nombre_origen`, `cuenta_destino`, `nombre_destinatario`.
- [deposito_bancario/parsers/mapeo.py](../deposito_bancario/parsers/mapeo.py): traduce las etiquetas crudas del OCR (que varían por banco/pantalla, ej. "Descripcion" vs "Motivo") a los campos canónicos de `Transferencia`, usando un diccionario de sinónimos normalizado (sin acentos, minúsculas). También filtra ruido conocido (botones como "Cancelar"/"Pagar", texto residual del status bar como "Resumen").

**Resultado de la prueba real:** de los 9 campos, se extrajeron correctamente `monto` ("1.00$us"), `nombre_banco` ("BANCO GANADERO S.A"), `motivo` ("Prueba"), `cuenta_destino` ("1310239392") y `nombre_destinatario` ("Montero Mojica Abel"). Los campos `numero_transferencia`, `numero_transaccion`, `cuenta_origen` y `nombre_origen` quedaron en `None`, correctamente, porque esa imagen es una **pantalla de confirmación de pago** (todavía con botones "Cancelar"/"Pagar"), no el comprobante final ya completado — esos datos no existen en esa pantalla, no es un error de extracción.

**Limitación conocida documentada:** el mapeo actual no distingue por contexto de sección (ej. si "Cuenta"/"Titular" aparecen bajo un encabezado "Destino" vs uno "Origen"); hoy asume que son del destinatario porque es el único caso probado. Ver nota en [business.md](./business.md#esquema-común-de-datos-a-extraer).

## 2026-08-05 — Segunda prueba real (BNB) y confirmación de la necesidad de templates por banco

**Contexto:** Se probó un segundo comprobante real, esta vez de BNB (`tests/fixtures/bnb.png`, un comprobante ya completado, no una pantalla de confirmación). Aparecieron 2 bugs reales con el enfoque genérico:
1. Valores largos partidos en 2 líneas por el OCR ("ARMANDO DEL" + "RIO CASTEDO") no se unían — arreglado en [parsers/layout.py](../deposito_bancario/parsers/layout.py): las filas que solo tienen valor (sin etiqueta) ahora se concatenan a la última etiqueta encontrada.
2. El mapeo por sinónimos exactos falló por completo con este comprobante porque usa frases distintas a Ganadero (ej. "La suma de Bs.:" en vez de "Monto") — se reemplazó por coincidencia de **palabras clave** (contains, no exact-match) en [parsers/mapeo.py](../deposito_bancario/parsers/mapeo.py), mucho más tolerante a la redacción de cada banco.
3. El umbral fijo de columna (`columna_valor_x=100`) que separaba etiqueta/valor por posición X funcionaba para Ganadero pero rompía en BNB, porque las etiquetas de BNB son más largas (llegan hasta x≈120). Esto **confirmó, con evidencia real, la necesidad de un parser/template por banco** (ya anticipada en [arquitectura.md](./arquitectura.md)) en vez de un único algoritmo genérico con constantes fijas.

**Implementación:** Se construyó el registry real (antes solo estaba documentado como pseudocódigo):
- [parsers/base.py](../deposito_bancario/parsers/base.py): `BankParser` con `columna_valor_x` configurable por subclase.
- [parsers/bnb.py](../deposito_bancario/parsers/bnb.py) (`columna_valor_x=160`) y [parsers/banco_ganadero.py](../deposito_bancario/parsers/banco_ganadero.py) (`columna_valor_x=100`), cada uno con su propia detección por palabra clave ("bnb"/"banco nacional de bolivia", "ganadero").
- [parsers/registry.py](../deposito_bancario/parsers/registry.py): `detectar_parser()` prueba los parsers registrados en orden y cae a `ParserGenerico` si ninguno coincide.

**Resultado:** ambos comprobantes reales (BNB y Ganadero) ahora se procesan correctamente con la detección automática del banco — `demo_estructurado.py <ruta_imagen>` funciona para los dos sin tocar código. Se agregaron los campos `fecha` y `hora` a `Transferencia` (no estaban pedidos explícitamente, pero el comprobante de BNB los mostraba y son datos obviamente relevantes en un registro financiero).

## 2026-08-05 — Pipeline de reintento + escalamiento a IA de visión

**Pedido:** Si PaddleOCR no logra leer bien una imagen, pedir que se vuelva a capturar y reintentar; si sigue fallando, recién ahí escalar a una IA con visión para que valide — pero solo si la imagen efectivamente parece un comprobante de pago (para no gastar el fallback caro en imágenes irrelevantes).

**Implementación:**
- [parsers/validacion.py](../deposito_bancario/parsers/validacion.py): `parece_comprobante()` (heurística barata por palabras clave típicas de un comprobante) y `calidad_ocr_aceptable()` (rechaza si se detectan muy pocas palabras o la confianza promedio es baja).
- [parsers/llm_parser.py](../deposito_bancario/parsers/llm_parser.py): `validar_con_ia_vision()`, el fallback final. **Todavía no implementado de verdad** — lanza `NotImplementedError` porque hace falta que el usuario confirme/configure una API key de un modelo con visión antes de conectar una llamada real y con costo.
- [pipeline.py](../deposito_bancario/pipeline.py): `procesar_comprobante()` orquesta el flujo completo: si la imagen no parece comprobante, rechaza de inmediato; si el OCR da baja calidad, reintenta captura (`capturar_foto()`) hasta `maximo_reintentos` veces; si se agotan los reintentos, recién ahí llama al fallback de IA.

**Resultado:** probado con los 2 comprobantes reales (BNB, Ganadero) — ambos tienen buena calidad de OCR, así que el pipeline los resuelve en el primer intento sin necesitar reintento ni IA, como se esperaba.

**Pendiente:** conectar `validar_con_ia_vision()` a una API real (Claude/GPT-4V/Gemini) cuando el usuario confirme qué proveedor usar y provea la API key — no se implementó una llamada real todavía para no asumir un gasto sin autorización explícita.

## 2026-08-05 — Dirección final: servicio REST

**Decisión del usuario:** el proyecto de depósito bancario terminará expuesto como un **servicio REST**, no como scripts de consola. Ver [business.md](./business.md#forma-final-del-proyecto).

**Impacto en el diseño actual:** ya compatible sin retrabajo mayor — `pipeline.procesar_comprobante()` devuelve un dataclass (`ResultadoProcesamiento`), no imprime resultados de negocio directamente. Pendiente de limpiar: los `print()` de progreso dentro de `pipeline.py` deberían pasar a logging antes de envolver esto en un endpoint. Pendiente de decidir: framework (FastAPI/Flask) y forma de recibir la imagen en el request.

## 2026-08-05 — Elegido FastAPI, primer endpoint funcionando

**Comparación pedida:** Flask vs. FastAPI — cuál es más liviano y sus ventajas/desventajas. Flask es más liviano en dependencias base (sin Pydantic), pero **se eligió FastAPI** por dos razones concretas de este proyecto: (1) ya existían `dataclasses`/modelos que se benefician de la validación automática de Pydantic, y (2) el futuro fallback a IA de visión implica una llamada de red externa, que conviene manejar `async` para no bloquear el servicio mientras espera respuesta — algo nativo en FastAPI y no en Flask.

**Cambio de diseño importante:** la lógica de "reintentar captura" de `pipeline.py` asumía una cámara local (tiene sentido en CLI, donde hay un usuario físico frente a la cámara). **En un servicio REST el servidor no tiene cámara** — ese reintento pasa a ser responsabilidad del cliente (la app que sube la imagen), no del servidor. Se refactorizó [pipeline.py](../deposito_bancario/pipeline.py) separando:
- `leer_comprobante()`: evaluación central sin decidir qué hacer si falla (¿es comprobante? ¿calidad aceptable? ¿qué banco?). Reutilizada por ambos flujos.
- `procesar_comprobante_cli()`: el flujo original con reintento por cámara, para uso local.
- El nuevo [api.py](../deposito_bancario/api.py) usa `leer_comprobante()` directamente y expone el reintento como parte del contrato HTTP: si la calidad es baja y no se agotaron los intentos, responde 422 pidiendo reenviar con `intento` incrementado; recién cuando el cliente ya agotó `max_intentos`, el servidor escala a `validar_con_ia_vision()`.

**Cambio adicional:** [models.py](../deposito_bancario/models.py): `Transferencia` pasó de `dataclass` a `BaseModel` de Pydantic, para que FastAPI la use directo como modelo de respuesta (serialización a JSON y documentación automática sin código extra).

**Endpoints implementados:**
- `GET /salud`: chequeo básico.
- `POST /comprobantes/procesar`: recibe la imagen como `multipart/form-data` (`archivo`) más los query params `intento` y `max_intentos`; devuelve `{"estado": "ok" | "rechazado" | "reintentar" | "ok_con_ia" | "error", ...}`.

**Verificado end-to-end:** se levantó el servidor (`uvicorn api:app`) y se probó con `curl` subiendo los 2 comprobantes reales (BNB, Ganadero) — ambos devolvieron el JSON de `Transferencia` correctamente vía HTTP. La documentación autogenerada en `/docs` (Swagger UI) también se confirmó accesible. El servidor de prueba se detuvo después de validar (no se dejó corriendo).
