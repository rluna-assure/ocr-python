# Arquitectura para escalar el proyecto de depósito bancario

Aplica al proyecto de **extracción de información de depósitos bancarios** ([decisiones.md](./decisiones.md), [conceptos-ocr.md](./conceptos-ocr.md)).

## El problema tiene 2 ejes de variación independientes

Es clave notar que hay **dos cosas que van a cambiar con el tiempo, por razones distintas**, y no hay que mezclarlas en el mismo código:

1. **El motor de OCR** (Tesseract hoy, PaddleOCR mañana, quizás una API en la nube después). Esto es una decisión técnica/de infraestructura.
2. **El diseño del comprobante** (cada banco en Bolivia — BNB, Banco Unión, BCP, Mercantil Santa Cruz, BancoSol, Fassil, Ganadero, FIE, etc. — tiene su propio layout: dónde va la fecha, el monto, el número de cuenta). Esto es un dato del dominio del negocio, no de infraestructura.

Si estas dos cosas quedan acopladas (ej. un parser que asume "Tesseract + formato de BNB" todo junto), cada banco nuevo o cada cambio de motor obliga a tocar todo. La solución es aplicar el mismo patrón a ambos ejes, pero como **jerarquías separadas**: **Strategy Pattern** para cada eje, más un **Registry/Factory** para elegir la estrategia correcta en tiempo de ejecución.

## Patrón general: Strategy + Registry (con salida normalizada)

```
Imagen del comprobante
       │
       ▼
[1] Preprocesamiento (OpenCV)              — igual para todos los bancos/motores
       │
       ▼
[2] OCR Engine (Strategy)                  — Tesseract | EasyOCR | PaddleOCR | Cloud API
       │   devuelve siempre el mismo formato: OCRResult (texto + bounding boxes + confianza)
       ▼
[3] Detección de banco (Registry)          — ¿qué plantilla/parser aplica?
       │
       ▼
[4] Bank Parser (Strategy)                 — BNBParser | BancoUnionParser | GenericoParser
       │   cada uno sabe extraer campos de SU layout
       ▼
[5] Modelo de salida común (Deposito)      — mismo esquema sin importar el banco/motor
```

La regla de oro: **todo lo que está a la derecha de una flecha no sabe nada de lo que hay a la izquierda más allá de la interfaz**. El parser de BNB no sabe si el texto vino de Tesseract o PaddleOCR. El pipeline no sabe cuántos bancos hay soportados.

## Eje 1 — Abstraer el motor OCR (Strategy Pattern)

```python
# ocr_engines/base.py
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
    def extraer(self, imagen) -> OCRResult:
        ...
```

```python
# ocr_engines/tesseract_engine.py
import pytesseract
from .base import OCREngine, OCRResult, Palabra

class TesseractEngine(OCREngine):
    def extraer(self, imagen) -> OCRResult:
        data = pytesseract.image_to_data(imagen, lang="spa", output_type=pytesseract.Output.DICT)
        palabras = [
            Palabra(texto=t, bbox=(x, y, x + w, y + h), confianza=float(c))
            for t, x, y, w, h, c in zip(
                data["text"], data["left"], data["top"], data["width"], data["height"], data["conf"]
            ) if t.strip()
        ]
        return OCRResult(texto_completo=" ".join(p.texto for p in palabras), palabras=palabras)
```

```python
# ocr_engines/paddle_engine.py
from paddleocr import PaddleOCR
from .base import OCREngine, OCRResult, Palabra

class PaddleEngine(OCREngine):
    def __init__(self):
        self._ocr = PaddleOCR(lang="es")

    def extraer(self, imagen) -> OCRResult:
        resultado = self._ocr.ocr(imagen)
        palabras = [
            Palabra(texto=texto, bbox=self._bbox_a_rect(bbox), confianza=conf)
            for bbox, (texto, conf) in resultado[0]
        ]
        return OCRResult(texto_completo=" ".join(p.texto for p in palabras), palabras=palabras)

    @staticmethod
    def _bbox_a_rect(bbox):
        xs = [p[0] for p in bbox]; ys = [p[1] for p in bbox]
        return (int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys)))
```

**El cambio de Tesseract a PaddleOCR se reduce a esto** en el pipeline:

```python
engine: OCREngine = TesseractEngine()   # hoy
engine: OCREngine = PaddleEngine()      # mañana, sin tocar nada más
```

## Eje 2 — Un parser por diseño de comprobante (Strategy + Registry)

Cada banco boliviano es una implementación distinta de la misma interfaz:

```python
# parsers/base.py
from abc import ABC, abstractmethod
from models import Deposito
from ocr_engines.base import OCRResult

class BankParser(ABC):
    @abstractmethod
    def coincide(self, resultado: OCRResult) -> bool:
        """¿Este resultado de OCR pertenece al layout de este banco?"""

    @abstractmethod
    def extraer_campos(self, resultado: OCRResult) -> Deposito:
        """Convierte el texto/posiciones crudas en un Deposito estructurado."""
```

```python
# parsers/bnb.py
import re
from .base import BankParser
from models import Deposito

class BNBParser(BankParser):
    NOMBRE_BANCO = "Banco Nacional de Bolivia"

    def coincide(self, resultado):
        return "banco nacional de bolivia" in resultado.texto_completo.lower() or "bnb" in resultado.texto_completo.lower()

    def extraer_campos(self, resultado):
        texto = resultado.texto_completo
        monto = re.search(r"(?:Bs\.?|BOB)\s*([\d.,]+)", texto)
        fecha = re.search(r"\d{2}/\d{2}/\d{4}", texto)
        cuenta = re.search(r"Cuenta[:\s]+(\d{6,})", texto, re.IGNORECASE)
        return Deposito(
            banco=self.NOMBRE_BANCO,
            monto=monto.group(1) if monto else None,
            fecha=fecha.group(0) if fecha else None,
            numero_cuenta=cuenta.group(1) if cuenta else None,
        )
```

```python
# parsers/banco_union.py — misma interfaz, otras reglas/regex/posiciones
class BancoUnionParser(BankParser):
    ...
```

```python
# parsers/generico.py — fallback cuando no se reconoce el banco
class ParserGenerico(BankParser):
    def coincide(self, resultado):
        return True  # siempre aplica como último recurso

    def extraer_campos(self, resultado):
        # best-effort: busca cualquier patrón de fecha/monto sin asumir layout
        ...
```

```python
# parsers/registry.py
from .bnb import BNBParser
from .banco_union import BancoUnionParser
from .generico import ParserGenerico

PARSERS_REGISTRADOS = [BNBParser(), BancoUnionParser()]  # orden = prioridad
PARSER_FALLBACK = ParserGenerico()

def detectar_parser(resultado):
    for parser in PARSERS_REGISTRADOS:
        if parser.coincide(resultado):
            return parser
    return PARSER_FALLBACK
```

**Agregar un banco nuevo (ej. Banco Ganadero) = crear `parsers/banco_ganadero.py` y sumarlo al registry.** No se toca el pipeline, ni los otros parsers, ni el motor de OCR. Esto es el principio Open/Closed en la práctica.

## Cómo detectar qué banco es (paso [3])

De más simple a más robusto — conviene empezar por la primera e ir subiendo solo si hace falta:

1. **Palabras clave en el texto OCR** (lo que muestran los ejemplos de arriba): buscar el nombre/sigla del banco en `texto_completo`. Es gratis (no requiere entrenar nada) y funciona bien porque casi todos los comprobantes imprimen el nombre del banco en algún lado.
2. **Template matching del logo con OpenCV** (`cv2.matchTemplate`): útil si el nombre del banco no siempre se lee bien por OCR pero el logo está en una posición más o menos fija.
3. **Clasificador de imagen (CNN)**: si las fotos son muy variadas (ángulos, recortes) y ni el texto ni el template matching son confiables. Curiosamente, esto reutiliza exactamente lo aprendido en el [proyecto de frutillas](./conceptos-cnn.md) (transfer learning con MobileNetV2), pero clasificando "¿de qué banco es este comprobante?" en vez de "¿qué fruta es?".

## Esquema de salida común

Sin importar el banco ni el motor de OCR, todo converge al mismo modelo:

```python
# models.py
from dataclasses import dataclass

@dataclass
class Deposito:
    banco: str | None
    fecha: str | None
    monto: str | None
    numero_cuenta: str | None
    numero_operacion: str | None = None
    titular: str | None = None
```

Esto es lo que permite que el resto de la aplicación (guardar en base de datos, mostrar en una UI, generar un reporte) no le importe de qué banco vino el dato.

## Resumen del pipeline completo

```python
# pipeline.py
def procesar_comprobante(imagen, engine: OCREngine) -> Deposito:
    imagen_lista = preprocesar(imagen)              # OpenCV: gris, deskew, denoise
    resultado_ocr = engine.extraer(imagen_lista)     # Strategy eje 1
    parser = detectar_parser(resultado_ocr)          # Registry eje 2
    return parser.extraer_campos(resultado_ocr)
```

## Opción adicional: usar un LLM (IA) en vez de/además de reglas por banco

Otra estrategia posible, cada vez más común en extracción de documentos, es reemplazar el `BankParser` basado en regex por un **LLM multimodal** (ej. Claude, GPT-4V, Gemini). Encaja en el mismo patrón (`BankParser`) porque, desde el punto de vista del pipeline, sigue siendo "algo que recibe el resultado de OCR (o directamente la imagen) y devuelve un `Deposito`" — solo cambia la implementación interna.

Dos formas de aplicarlo:

1. **LLM como extractor directo desde la imagen**: se le manda la imagen del comprobante al modelo con un prompt pidiendo que devuelva un JSON con los campos (`banco`, `fecha`, `monto`, `numero_cuenta`, ...). Se salta el OCR tradicional por completo.
2. **LLM como post-procesador del texto OCR**: se sigue usando Tesseract/PaddleOCR para sacar el texto crudo, y en vez de escribir regex por banco, se le pasa ese texto al LLM pidiéndole que identifique el banco y extraiga los campos. Es más barato que mandar la imagen completa y sirve como reemplazo directo del `BankParser` genérico.

```python
# parsers/llm_parser.py — implementa la misma interfaz BankParser
class LLMParser(BankParser):
    def coincide(self, resultado):
        return True  # se usa como fallback universal, no necesita reglas por banco

    def extraer_campos(self, resultado):
        respuesta = llamar_llm(prompt_extraccion(resultado.texto_completo))
        return Deposito(**json.loads(respuesta))
```

### Ventajas

- No hay que escribir ni mantener un parser por cada banco boliviano — cubre diseños nuevos o no vistos sin cambiar código.
- Tolera mejor variaciones de calidad de imagen, ángulos raros, e incluso puede leer algo de texto manuscrito (a diferencia del OCR tradicional, ver [conceptos-ocr.md](./conceptos-ocr.md#el-problema-de-lo-manuscrito)).

### Riesgos (importantes tratándose de datos bancarios)

- **Alucinación**: el modelo puede devolver un monto o número de cuenta *con formato correcto pero valor incorrecto*, y a diferencia de un regex que falla de forma visible (no matchea), un LLM puede "inventar" un valor plausible sin avisar. Este es el riesgo más serio del enfoque.
- **Costo por comprobante procesado** (a diferencia de Tesseract/PaddleOCR, que son gratis una vez instalados).
- **Latencia** (llamada a una API externa vs. procesamiento local).
- **Privacidad**: se envían datos financieros a un tercero, igual que con las APIs de OCR en la nube (ver [conceptos-ocr.md](./conceptos-ocr.md)).
- **Menos determinista y más difícil de testear** que un regex: el mismo comprobante puede, en teoría, dar resultados levemente distintos entre llamadas.

### Modelos livianos que se pueden auto-hospedar (sin depender de una API en la nube)

Para no perder la ventaja de "costo marginal $0 y sin rate limits externos" (ver [comparativa de costo y escalamiento](#comparativa-de-costo-y-límites-al-escalar)) al usar un LLM como fallback, conviene auto-hospedar un modelo de visión-lenguaje **liviano** en vez de llamar a una API paga:

| Modelo | Tamaño aprox. | Notas |
|---|---|---|
| **Florence-2** (Microsoft) | 0.23B / 0.77B parámetros | Muy liviano, entrenado específicamente para tareas de documentos/OCR, corre en CPU o GPU chica. Licencia permisiva (MIT). |
| **Moondream2** | ~2B parámetros | Pensado para edge/bajo recurso, rápido, buena lectura de imágenes. |
| **SmolVLM** (Hugging Face) | Variantes pequeñas (~256M–2B) | Diseñado explícitamente para eficiencia y despliegue liviano. |
| **Qwen2.5-VL 3B** | 3B parámetros | Más capaz que los anteriores, algo más pesado; corre con cuantización en una GPU modesta. |

Estos modelos se ejecutan localmente (vía `transformers` de Hugging Face u ONNX), por lo que mantienen el mismo modelo de costo que Tesseract/PaddleOCR (marginal $0, sin rate limits de un proveedor externo) mientras dan la flexibilidad de un LLM para layouts de bancos no reconocidos — evitan el problema de "la IA me limita" descrito en la comparativa de costo, a diferencia de llamar a Claude/GPT-4V/Gemini por API.

**Trade-off a tener en cuenta:** requieren más recursos de cómputo propio que Tesseract/PaddleOCR (idealmente una GPU, aunque los más chicos como Florence-2 toleran CPU), y siguen teniendo el riesgo de alucinación descrito arriba, por lo que la recomendación de validación cruzada aplica igual.

### Recomendación: híbrido, no reemplazo total

No conviene usar el LLM como única fuente de verdad para datos financieros sin validación. Un patrón más seguro:

- **Parsers por banco (regex/reglas) como camino principal** para los bancos ya soportados: rápido, gratis, determinista, auditable.
- **LLM como fallback** cuando el `Registry` no reconoce el banco (en vez de, o adicional a, el `ParserGenerico`), para no dejar el comprobante sin procesar.
- **Validación cruzada**: si se usa el LLM, agregar una capa de verificación antes de confiar en el dato (ej. que el monto tenga un formato numérico válido, que el número de cuenta tenga la longitud esperada, o incluso correr el mismo comprobante por el parser de regex y el LLM y marcar para revisión manual si los resultados no coinciden).

## Comparativa de costo y límites al escalar

Pregunta clave para decidir la estrategia principal: **¿qué opción es más barata y no me pone un techo externo cuando crezca el volumen de comprobantes procesados?**

| Opción | Costo marginal por comprobante | ¿Rate limits de un proveedor externo? | Qué define el techo de escala |
|---|---|---|---|
| Tesseract (self-hosted) | $0 | No | Tu propio hardware (CPU) |
| EasyOCR (self-hosted) | $0 | No | Tu propio hardware (CPU/GPU) |
| PaddleOCR (self-hosted) | $0 | No | Tu propio hardware (CPU/GPU) |
| API en la nube (Textract/Vision/Azure) | Cobra por página/documento procesado | Sí — requests por segundo limitados por el proveedor, hay que pedir aumento de cuota | Tu presupuesto + cuota que te habilite el proveedor |
| LLM multimodal (Claude/GPT-4V/Gemini) | Cobra por tokens (imagen + salida), típicamente el más caro por documento de todas las opciones | Sí — rate limits del proveedor (requests/tokens por minuto) | Tu presupuesto + cuota/tier de la API |

**Conclusión:** las 3 opciones **self-hosted (Tesseract, EasyOCR, PaddleOCR) son las únicas con costo marginal cero y sin límite externo de requests** — el crecimiento de tu app depende solo de tu propia infraestructura, no de la política de precios/cuotas de un tercero. Las APIs en la nube y, más todavía, los LLMs, atan tu capacidad de escalar a cuánto estés dispuesto a pagar y a los límites que el proveedor te habilite.

**Recomendación concreta:** para que la IA no te limite al escalar, la estrategia principal debe ser **self-hosted (PaddleOCR por precisión, o Tesseract por simplicidad)**. Reservar el LLM únicamente como fallback opcional para los casos que el `Registry` no reconoce (ver sección anterior), no como camino principal — así el costo y la disponibilidad de tu app no dependen linealmente del volumen de comprobantes que proceses.

> Nota: los precios exactos de las APIs en la nube y de los LLMs cambian con frecuencia — esta comparación es sobre el **modelo** de costo (marginal por documento + límites de proveedor) y no sobre cifras puntuales, que conviene chequear en la página de precios vigente al momento de decidir.

## Por qué este patrón conviene para este caso concreto

- **Cambiar de Tesseract a PaddleOCR** más adelante: se implementa `PaddleEngine`, se cambia una línea en `pipeline.py`. Ningún parser se toca.
- **Cada banco boliviano con diseño distinto**: se resuelve sumando parsers, no con `if/elif` gigantes ni regex mezcladas de todos los bancos en un solo lugar.
- **Comprobantes de bancos nuevos o no reconocidos**: el `ParserGenerico` evita que el sistema falle por completo, degradando a extracción best-effort.
- **Testeable**: cada `OCREngine` y cada `BankParser` se puede probar de forma aislada con imágenes/textos de ejemplo, sin depender de los demás.
