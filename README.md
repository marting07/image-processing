# image-processing

Laboratorio de procesamiento digital de imágenes y visión computacional. Cada
práctica conectará una ecuación, un cálculo pequeño que se pueda comprobar a
mano y un experimento interactivo.

**Etapa 0 · Contrato de imágenes.** Ya se pueden validar matrices de píxeles y
ejecutar las pruebas. La ventana PyQt6 y la lectura de archivos se incorporarán
en la siguiente etapa.

## Primera comprobación

Desde la raíz del repositorio, con Python 3.13 en macOS o Linux, prepara un
entorno aislado y ejecuta la suite.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -B -m unittest discover -s tests -v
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
