# Cómo funciona una CNN (Red Neuronal Convolucional)

Aplica al proyecto de **clasificación de frutillas** ([decisiones.md](./decisiones.md)).

## Idea general

Una CNN es una red neuronal diseñada para procesar imágenes. En vez de conectar cada píxel con cada neurona (como una red densa tradicional), usa **filtros pequeños que se deslizan sobre la imagen** buscando patrones locales. Esto la hace mucho más eficiente y buena detectando cosas como bordes, texturas y formas, sin importar en qué parte de la imagen aparezcan.

## Las capas, en orden

1. **Capa convolucional (Conv2D)**
   Aplica varios "filtros" (matrices pequeñas, ej. 3x3) que recorren la imagen. Cada filtro se especializa en detectar un patrón: un borde vertical, un cambio de color, una textura. El resultado es un "mapa de características" (feature map) por cada filtro.

2. **Función de activación (ReLU)**
   Introduce no-linealidad: deja pasar los valores positivos y anula los negativos. Sin esto, apilar capas sería matemáticamente equivalente a una sola capa lineal.

3. **Pooling (ej. MaxPooling)**
   Reduce el tamaño del mapa de características quedándose con el valor más representativo de cada región (ej. el máximo en un bloque 2x2). Esto reduce el costo computacional y hace que la red sea más tolerante a pequeños desplazamientos del objeto en la imagen.

4. **Repetición de bloques Conv → ReLU → Pooling**
   Las primeras capas detectan patrones simples (bordes, colores). Las capas más profundas combinan esos patrones simples en conceptos más complejos (una forma redonda, una textura rugosa, y finalmente "esto se parece a una frutilla").

5. **Flatten + capas totalmente conectadas (Dense)**
   Al final, el mapa de características se "aplana" a un vector y pasa por una o más capas densas tradicionales que combinan toda la información extraída.

6. **Capa de salida (Softmax)**
   Produce una probabilidad por cada clase posible (ej. "frutilla", "manzana", "no es fruta"). La clase con mayor probabilidad es la predicción final.

## Entrenamiento

La red empieza con filtros aleatorios. Durante el entrenamiento se le muestran muchas imágenes ya etiquetadas (ej. fotos de frutillas vs. otras frutas) y, mediante **backpropagation** y **descenso de gradiente**, va ajustando los valores de los filtros para minimizar el error de predicción.

## Transfer learning (clave para un primer proyecto)

Entrenar una CNN desde cero requiere miles de imágenes y mucho tiempo de cómputo. En la práctica, para un proyecto como el de las frutillas conviene usar **transfer learning**:

- Se parte de una red ya entrenada en un dataset enorme (ej. ImageNet), como `MobileNetV2`, `ResNet50` o `EfficientNet`.
- Esa red ya "sabe" detectar bordes, texturas y formas generales.
- Se congelan sus capas iniciales y se reemplaza/entrena solo la parte final (el "clasificador") con las propias imágenes (frutillas, etc.).
- Resultado: buenos resultados con cientos de imágenes en vez de decenas de miles, y en minutos/horas en vez de días.

## Librerías típicas en Python

- **TensorFlow / Keras**: API de alto nivel, buena para empezar (`tf.keras.applications` trae modelos pre-entrenados listos para transfer learning).
- **PyTorch**: más flexible/control, muy usado en investigación (`torchvision.models` también trae modelos pre-entrenados).

## Flujo típico del proyecto de frutillas

1. Recolectar/descargar dataset de imágenes etiquetadas (frutillas y otras clases).
2. Preprocesar: redimensionar, normalizar píxeles, aumentar datos (data augmentation: rotaciones, flips, zoom) para evitar overfitting.
3. Cargar modelo pre-entrenado (transfer learning) y adaptar la capa de salida al número de clases propio.
4. Entrenar solo la parte final unas cuantas épocas.
5. Evaluar con imágenes de prueba (accuracy, matriz de confusión).
6. (Opcional) Fine-tuning: descongelar algunas capas superiores del modelo base y reentrenar con tasa de aprendizaje baja para afinar más.
