# Cómo funciona el OCR (Optical Character Recognition)

Aplica al proyecto de **extracción de información de un depósito bancario** ([decisiones.md](./decisiones.md)).

## Idea general

OCR es el proceso de convertir texto que está "dibujado" dentro de una imagen (una foto o un escaneo) en texto digital editable/buscable (una cadena de caracteres). No es un solo paso, sino un pipeline con varias etapas.

## Pipeline típico

1. **Preprocesamiento de imagen**
   - Escala de grises.
   - Binarización (blanco/negro puro) para separar el texto del fondo.
   - Corrección de inclinación (*deskew*) si la foto/escaneo está torcido.
   - Eliminación de ruido (manchas, sombras).
   - Esto es crítico: un buen preprocesamiento mejora muchísimo la precisión del OCR, sobre todo con fotos de celular (mala luz, ángulo, sombras) como suele pasar con comprobantes bancarios.

2. **Detección de texto / layout**
   El motor necesita encontrar *dónde* hay texto en la imagen: bloques, líneas y palabras. En un depósito bancario esto es importante porque el texto está distribuido en campos (fecha, monto, número de cuenta, sucursal, etc.), no en párrafos corridos.

3. **Segmentación**
   División de las líneas detectadas en palabras y, en motores más clásicos, en caracteres individuales.

4. **Reconocimiento (el "OCR" propiamente dicho)**
   - **Motores clásicos** (ej. Tesseract en sus versiones antiguas): comparan la forma de cada carácter contra patrones conocidos.
   - **Motores modernos basados en deep learning** (Tesseract 4+, EasyOCR, PaddleOCR, TrOCR): usan redes neuronales (combinaciones de CNN + RNN/LSTM, o Transformers) entrenadas con millones de ejemplos de texto real, lo que les permite reconocer palabras completas y ser más robustos a fuentes, ruido y ligeras deformaciones.

5. **Post-procesamiento**
   - Corrección con diccionarios/modelos de lenguaje (para arreglar errores obvios).
   - Extracción de campos específicos: aquí es donde OCR puro no alcanza y se agrega lógica extra (ver abajo).

## OCR puro vs. "extracción de información" (lo que realmente necesita el proyecto del depósito)

Sacarle el texto crudo a la imagen es solo el primer paso. Para un depósito bancario el objetivo real es estructurado: identificar *qué* texto corresponde a *qué campo* (fecha, monto, número de cuenta, titular, banco). Formas comunes de lograrlo:

- **Reglas / expresiones regulares (regex)**: buscar patrones típicos (ej. montos con `$` y decimales, fechas en formato `dd/mm/aaaa`, números de cuenta con cierta cantidad de dígitos).
- **Posición en el layout**: si el formato del comprobante es siempre el mismo (una plantilla fija del banco), se puede definir de antemano en qué región de la imagen está cada campo y aplicar OCR solo a esa región.
- **Modelos de extracción de información (NER - Named Entity Recognition)**: para casos más generales/variados, donde no se puede asumir una plantilla fija.

## El problema de lo manuscrito

Si el comprobante tiene campos escritos a mano (muy común en depósitos bancarios, ej. el monto o la firma), el problema cambia de categoría:
- Texto **impreso/tipeado** → OCR tradicional, buena precisión "out of the box".
- Texto **manuscrito** → se necesita **HTR (Handwritten Text Recognition)**, un problema notablemente más difícil, con más variabilidad y menor precisión incluso con los mejores modelos actuales.

Conviene empezar con comprobantes impresos/digitales y, si se quiere, subir de dificultad más adelante con manuscritos.

## Librerías/herramientas típicas en Python

### Tesseract (`pytesseract`)

- **Qué es**: wrapper en Python del motor Tesseract (proyecto de Google, open source). Desde la v4 usa un motor de reconocimiento basado en LSTM.
- **Instalación**: requiere el binario de Tesseract instalado en el sistema (`brew install tesseract` en macOS) + `pip install pytesseract pillow`.
- **Ejemplo**:
  ```python
  import pytesseract
  from PIL import Image

  texto = pytesseract.image_to_string(Image.open("deposito.png"), lang="spa")
  print(texto)
  ```
- **Pros**: gratis, 100% local (sin enviar datos a terceros), liviano, muy documentado, buen soporte de español.
- **Contras**: sensible a la calidad de la imagen (necesita buen preprocesamiento previo con OpenCV), detección de layout básica (no distingue bien tablas/campos por sí solo), configuración de idiomas/paths a veces molesta.
- **Cuándo conviene**: para aprender los fundamentos del pipeline OCR y para documentos impresos limpios.

### EasyOCR

- **Qué es**: motor basado en deep learning (PyTorch por debajo), pensado para ser fácil de usar sin configuración de binarios externos.
- **Instalación**: `pip install easyocr` (la primera vez descarga los modelos pre-entrenados).
- **Ejemplo**:
  ```python
  import easyocr

  reader = easyocr.Reader(["es"])
  resultados = reader.readtext("deposito.png")
  for bbox, texto, confianza in resultados:
      print(texto, confianza)
  ```
- **Pros**: instalación simple (todo vía pip, sin binarios externos), da directamente las coordenadas (bounding boxes) de cada texto detectado, funciona razonablemente bien con fotos de celular.
- **Contras**: más lento que Tesseract en CPU (mejora mucho con GPU), modelos pesados (varios cientos de MB), menos preciso que PaddleOCR en documentos con layout complejo.
- **Cuándo conviene**: buen punto medio cuando se quiere algo más robusto que Tesseract sin complicarse con la instalación.

### PaddleOCR

- **Qué es**: framework de OCR de Baidu, referente actual en precisión open source. Incluye detección de texto, reconocimiento y un módulo extra (`PP-Structure`) para detectar layout y tablas.
- **Instalación**: `pip install paddlepaddle paddleocr` (más pesado de instalar, con más dependencias que las anteriores).
- **Ejemplo**:
  ```python
  from paddleocr import PaddleOCR

  ocr = PaddleOCR(lang="es")
  resultados = ocr.ocr("deposito.png")
  for linea in resultados[0]:
      bbox, (texto, confianza) = linea
      print(texto, confianza)
  ```
- **Pros**: mejor precisión open source disponible hoy, `PP-Structure` ayuda mucho para documentos estructurados como comprobantes (detecta tablas y regiones), buen rendimiento incluso en CPU comparado con EasyOCR.
- **Contras**: instalación más pesada/frágil (dependencias de Paddle, versiones de Python/SO a veces dan problemas), documentación parcialmente en chino/menos pulida en inglés, curva de aprendizaje algo mayor.
- **Cuándo conviene**: cuando se necesita la mejor precisión posible sin pagar por una API, y/o cuando el layout del documento (tablas, campos) importa mucho.
- **Diagnóstico e instalación real en esta máquina (macOS Intel, 2026-08-05)**: con Python 3.13 (el que trae el sistema) PaddleOCR falló de dos formas distintas — `paddleocr` 3.7.0 + `paddlepaddle` 3.0.0 rompía en inferencia por un bug interno del nuevo motor PIR de Paddle (`ValueError: ... strides ... pir::Int32Attribute`); y `paddleocr` 2.7.3 ni siquiera importaba porque depende de `imghdr`, módulo que Python eliminó de su librería estándar en la 3.13.
- **Solución aplicada**: instalar **Python 3.11** (`brew install python@3.11`) exclusivamente para este subproyecto, y fijar versiones anteriores al motor PIR: `paddlepaddle==2.6.2` + `paddleocr==2.7.3` + `numpy==1.26.4` (versión anterior a 2.x para evitar un conflicto de ABI con `opencv-python`). Con esa combinación, verificada en [deposito_bancario/requirements.txt](../deposito_bancario/requirements.txt), la extracción de texto funciona correctamente y con confianza >98% sobre un comprobante de prueba.
- **Comparación real con Tesseract**: en la misma máquina, Tesseract se instaló con `brew install tesseract` en ~15s y extrajo texto correctamente al primer intento, sin necesidad de fijar versiones específicas ni cambiar de intérprete de Python. La conclusión práctica se mantiene: **para arrancar, Tesseract sigue siendo más simple**; PaddleOCR requiere un entorno propio (Python 3.11 + versiones específicas) pero, una vez resuelto ese setup, funciona bien y con muy buena precisión — ver el código real en [deposito_bancario/ocr_engines/paddle_engine.py](../deposito_bancario/ocr_engines/paddle_engine.py).

### OpenCV (`cv2`)

- **Qué es**: no es un motor de OCR, es la librería estándar de visión por computadora. Se usa **junto con** cualquiera de los motores anteriores para el preprocesamiento.
- **Instalación**: `pip install opencv-python`.
- **Usos típicos en este proyecto**: escala de grises (`cv2.cvtColor`), binarización (`cv2.threshold`), corrección de inclinación (`cv2.warpAffine` tras detectar el ángulo), reducción de ruido (`cv2.fastNlMeansDenoising`), detección de contornos/regiones (`cv2.findContours`) para recortar solo la zona del comprobante.
- **Es imprescindible** en cualquiera de las 3 opciones anteriores si las imágenes vienen de fotos de celular (mala luz, ángulo, fondo).

### APIs en la nube (Google Vision, AWS Textract, Azure Document Intelligence)

- **Qué son**: servicios pagos donde se envía la imagen por API y devuelven el texto (y en algunos casos, campos ya estructurados).
- **Instalación**: SDKs oficiales, ej. `pip install boto3` (AWS), `pip install google-cloud-vision`, `pip install azure-ai-formrecognizer`.
- **Detalle relevante para este proyecto**: AWS Textract tiene un modo `AnalyzeExpense` diseñado específicamente para recibos/comprobantes financieros que ya devuelve pares campo-valor (ej. `"TOTAL": "150.00"`) sin que vos escribas regex. Azure Document Intelligence tiene modelos prebuilt similares (`prebuilt-receipt`).
- **Pros**: mayor precisión general (entrenados con datasets masivos y actualizados constantemente), extracción de campos estructurados "gratis" (menos código propio), sin infraestructura que mantener, escalan automáticamente con la demanda.
- **Contras**: costo por documento procesado, dependencia de un proveedor externo, requiere enviar datos potencialmente sensibles (info bancaria) a un tercero — importante si hay requisitos de privacidad/compliance, necesita conexión a internet.
- **Cuándo conviene**: cuando el objetivo es un producto en producción y no un proyecto de aprendizaje, o cuando la precisión y el time-to-market importan más que el costo.

## Recomendación: cuál conviene y cuál escala mejor

**Para aprender ahora:** empezar con **Tesseract + OpenCV**. Es la combinación más simple para entender el pipeline completo (preprocesar → reconocer → extraer campos) sin pelear con instalaciones pesadas.

**Para escalar después**, la respuesta depende de qué tipo de "escalar" te importa:

- Si "escalar" significa **mejor precisión y quedarte 100% open source/gratis** (self-hosted, sin depender de terceros ni pagar por documento): el camino es migrar a **PaddleOCR**. Es hoy el motor open source más preciso y, con `PP-Structure`, entiende mejor el layout de un comprobante (campos, tablas) que Tesseract o EasyOCR. Es la opción que más conviene si el proyecto puede crecer en volumen de documentos pero querés mantener costo marginal cero y control total de los datos (relevante tratándose de info bancaria).
- Si "escalar" significa **pasar a producción rápido, sin mantener infraestructura de ML, y no te importa pagar por documento**: la respuesta es una **API en la nube** (AWS Textract con `AnalyzeExpense` es la más directa para este caso de uso, porque ya devuelve campos estructurados en vez de solo texto crudo). Es la opción que menos código propio de extracción requiere y la que mejor tolera documentos muy variados o de mala calidad, a cambio de costo recurrente y de enviar los datos a un tercero.

**Recomendación concreta para este proyecto:** arrancar con Tesseract para aprender el flujo completo, diseñar el código con el motor OCR desacoplado del resto (una función `extraer_texto(imagen) -> texto` fácil de reemplazar), y si más adelante el volumen o la precisión lo piden, migrar esa función a PaddleOCR (si la prioridad es gratis/privacidad) o a AWS Textract (si la prioridad es velocidad de desarrollo y no importa el costo).

## Flujo típico del proyecto de depósito bancario

1. Conseguir imágenes de ejemplo de comprobantes de depósito (impresos idealmente para empezar).
2. Preprocesar cada imagen con OpenCV (gris, binarización, deskew).
3. Aplicar OCR (Tesseract o EasyOCR) para obtener el texto crudo con sus posiciones (bounding boxes).
4. Definir reglas/regex (o coordenadas si el formato es fijo) para extraer: fecha, monto, número de cuenta, sucursal, etc.
5. Validar los resultados contra ejemplos reales y ajustar reglas/preprocesamiento según los errores encontrados.
6. (Opcional) Estructurar la salida como JSON o guardarla en una base de datos/planilla.
