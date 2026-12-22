# image-processing

Laboratorio de procesamiento digital de imágenes y visión computacional. Cada
práctica conecta una ecuación, un cálculo pequeño que se pueda comprobar a
mano y un experimento interactivo.

**Etapa 1 · Del archivo al píxel.** El visor PyQt6 permite abrir imágenes,
generar cinco patrones, separar canales RGB, calcular el promedio en gris e
inspeccionar la matriz de 5 × 5 que rodea al píxel seleccionado.
**Comparar RGB** muestra los tres canales en color o en intensidad junto con
la imagen recompuesta. El zoom y la selección se sincronizan en los cuatro paneles.

**Etapa 2 · Experimentos.** Compara la entrada y la salida de brillo o
negativo. **Aplicar** calcula a resolución completa y **Usar resultado como
entrada** permite encadenar. La [segunda práctica](docs/experimentos.md)
muestra por qué el negativo de 100 da 155 y el de 100 con brillo +20 da 135.

## Ejecutar el laboratorio

Desde la raíz del repositorio, con Python 3.13 en macOS o Linux, prepara un
entorno aislado.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m image_processing
```

Elige **Generar patrón → Barras RGB** y selecciona la barra roja. Cambia a
**Gris** y comprueba que la intensidad sea 85. La [primera práctica](docs/del-archivo-al-pixel.md)
explica los controles, los límites de lectura y las operaciones paso a paso.

## Pruebas

```sh
QT_QPA_PLATFORM=offscreen python -B -m unittest discover -s tests -v
```

Prueba con una imagen gris de dos filas y tres columnas en el intérprete de Python.

```python
import numpy as np
from image_processing.core.image import validate_image

image = np.array([[0, 64, 128], [32, 96, 255]], dtype=np.uint8)
validate_image(image)
print(image[1, 2])  # 255
```

El validador devuelve `None` al aceptar una imagen. Comprueba el tipo y las
dimensiones sin modificar los datos. Admite gris `(alto, ancho)` y RGB
`(alto, ancho, 3)` con muestras `uint8`. Un tipo incorrecto produce `TypeError`
y una forma inválida produce `ValueError`.

## Qué estudiar y cómo contribuir

- [Temario y fuentes](docs/temario.md) · Visión Computacional I y II de la UMSNH y una ruta de reconocimiento de patrones.
- [Arquitectura](docs/arquitectura.md) · Límites de NumPy, controles numéricos y estado del laboratorio.
- [Hoja de ruta](ROADMAP.md) · Entregas y criterios de aceptación.
- [Guía de contribución](AGENTS.md) y [reporte privado de vulnerabilidades](SECURITY.md).

Los ejemplos y pruebas usan datos sintéticos. Los textos docentes y las
fotografías personales se conservan fuera del repositorio.
