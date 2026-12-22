# Hoja de ruta

La primera versión publicada, [v0.1.0](https://github.com/marting07/image-processing/releases/tag/v0.1.0), reúne las unidades 1 y 2 de Visión
Computacional I y añade histogramas. Cada etapa tiene su propia solicitud
de cambios y se verifica sobre el último commit.

| Etapa | Entrega | Evidencia para cerrar |
| --- | --- | --- |
| 0 · Base | Contrato de matrices, pruebas, guías y controles de GitHub | CI ejecuta casos positivos y negativos. La configuración del repositorio se verifica por separado. |
| 1 · Del archivo al píxel | Carga, patrones sintéticos, zoom, inspección RGB y gris en PyQt6 | Un píxel rojo puro da 85 al promediar canales. La recomposición RGB conserva cada muestra en ambas modalidades. Un archivo inválido preserva el estado. |
| 2 · Experimentos | Brillo, negativo, vista previa, aplicación, encadenamiento y restauración | Partir de 100, sumar 20 y aplicar negativo da 135 al encadenar y 155 de forma independiente. Cancelar una tarea no altera la entrada. |
| 3 · Intensidad | Contraste, rango 10–50, sigmoide, umbral e histogramas por canal | Los conteos de cada canal suman el número de píxeles. La suma de 250 y 20 se satura a 255. |
| 4 · Vecindades | Media y filtro binomial, ventanas impares, tres bordes y cálculo por píxel | Un impulso central de 180 en 5 × 5 produce nueve valores de 20 con media de 3 × 3. |
| 5 · Geometría | Transformaciones afines y proyectivas, vecino más cercano y bilineal | La identidad conserva la última fila y columna. La aplicación rechaza una transformación singular. |
| 6 · Validación | Instalación limpia, controles numéricos, cierre, memoria y documentación | Repetir todas las prácticas y revisar la evidencia antes de etiquetar la revisión aprobada. |

La [práctica de la etapa 1](docs/del-archivo-al-pixel.md) permite verificar el visor y los cálculos de color.
La [práctica de la etapa 2](docs/experimentos.md) compara el cálculo independiente con el encadenado.

La [práctica de la etapa 3](docs/intensidad.md) relaciona los cambios de intensidad con los conteos por canal.

La [práctica de la etapa 4](docs/vecindades.md) compara la media y los pesos binomiales con Lena.

La [práctica de la etapa 5](docs/geometria.md) recorre las transformaciones afines y proyectivas y la interpolación.

La [validación de la etapa 6](docs/validacion.md) distingue las pruebas
automáticas de las comprobaciones locales previas a publicar v0.1.0.

## Unidad 3 de Visión I · Después de v0.1.0

La [etapa 7](docs/convolucion.md) introduce convolución y correlación
bidimensionales. Se comprueba la orientación con un impulso y un núcleo
asimétrico. La media y el binomial directos deben coincidir píxel por píxel
con las dos pasadas separables de la etapa 4.

## Unidad 4 de Visión I · Fourier

La [etapa 8](docs/fourier.md) compara DFT y FFT, inspecciona magnitud y
fase y mide la reconstrucción con la transformada inversa. Una constante
solo aporta continua. En dimensiones compatibles se contrastan ambas
transformadas sobre las mismas muestras.

## Unidad 5 de Visión I · Filtrado

La [etapa 9](docs/filtrado.md) compara el filtrado espacial y frecuencial
con borde periódico. Las bandas complementarias deben recuperar la entrada
antes de cuantizar. Se estudian también las máscaras ideal, gaussiana y
Butterworth.

## Unidad 6 de Visión I · Aplicaciones

La [etapa 10](docs/registro.md) estima una transformación afín de seis
parámetros. Se comprueba la recuperación de una traslación y de un movimiento
combinado mediante el error de las esquinas y el RMSE en el área común.

La [etapa 11](docs/estereoscopia.md) introduce estereoscopía con pares
rectificados. Se comprueban la búsqueda en ambos sentidos, el error de
disparidad, la cobertura y el efecto de la calibración sobre la profundidad.

La [etapa 12](docs/flujo-optico.md) estima un campo disperso mediante
Lucas–Kanade piramidal. Se comprueban el desplazamiento subpíxel, los
movimientos opuestos, la cobertura y el error de los destinos estimados.

Queda segmentación para cerrar la unidad. El [temario](docs/temario.md)
detalla los cursos y la ruta de reconocimiento posterior.

## Inicio de Visión Computacional II

La primera unidad incluirá la [transformada de Hough para rectas y círculos](docs/temario.md#hough-en-la-primera-unidad).
Después de estudiar puntos y bordes, se implementará primero la detección
de rectas y después la de circunferencias con radio fijo y variable. Ambas
prácticas precederán a regularización.
