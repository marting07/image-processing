# Matriz de trazabilidad de Visión

[Apuntes de Félix Calderón Solorio](https://lc.fie.umich.mx/~calderon/vision/Notas/vision.pdf) · 22 de noviembre de 2021 · [copia archivada](https://web.archive.org/web/20250710153946id_/https://lc.fie.umich.mx/~calderon/vision/Notas/vision.pdf) · [plan de recuperación](../ROADMAP.md).

Se incluye cada entrada numerada del índice con la página impresa de inicio. Hay apartados principales, subapartados y ejemplos. Los totales cuentan filas y no miden porcentaje de aprendizaje. Los nombres de capítulo están abreviados. Los controles propuestos para cada fila son criterios de trabajo.

La línea base es [main en 005d19d](https://github.com/marting07/image-processing/commit/005d19d5f605f41ee63d8d630990ef09a7860ab1), tras la PR #15. La revisión documental identifica código, pruebas y prácticas disponibles. La etapa 12 queda fuera del recuento.

- **Con evidencia** indica que existen implementación, pruebas relacionadas y práctica. El control se debe revalidar al cerrar el bloque.
- **Adaptado** identifica el visor PyQt6 equivalente al ejemplo en Java.
- **Parcial** indica que se puede reutilizar parte del trabajo. La última columna detalla lo que falta comprobar o desarrollar.
- **Pendiente** indica que no se identificó cobertura específica del apartado o su ejemplo. Puede existir un motor reutilizable.

## Seguimiento por PR

Revisar la matriz en cada PR. Mantener las páginas, los identificadores y los recuentos iniciales como referencia histórica. Para cada apartado o ejemplo trabajado, añadir en su celda **Evidencia** un enlace al registro de esa PR en esta misma matriz. Mostrar en el enlace el estado vigente. Conservar las referencias previas para poder seguir la evolución.

Cada registro debe identificar el apartado y la PR, indicar el estado anterior y el actual e incluir lo siguiente.

- Enlaces a la implementación, la prueba concreta y el experimento reproducible con sus parámetros. Para teoría, enlazar la derivación, sus supuestos y la comprobación o el contraejemplo.
- Resultado esperado, tolerancia cuando corresponda, resultado observado y revisión probada. Usar ejemplos sintéticos para la evidencia pública.
- Criterios que faltan y siguiente comprobación. Mantener **Parcial** si queda trabajo sin verificar. Usar **Verificado** solo al cumplir el control de cierre completo. Verificar cada ejemplo por separado aunque comparta implementación.

Antes de integrar, contrastar la última revisión con las filas y los registros enlazados. Si la PR no afecta a ningún apartado, explicarlo en la descripción sin modificar la cobertura.

## Cobertura al inicio

| Capítulo | Filas | Con evidencia | Adaptado | Parcial | Pendiente |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1. Imágenes y operadores | 14 | 7 | 1 | 4 | 2 |
| 2. Procesamiento de señales | 11 | 0 | 0 | 1 | 10 |
| 3. Sistemas | 11 | 0 | 0 | 0 | 11 |
| 4. Correlación y convolución | 17 | 3 | 0 | 7 | 7 |
| 5. Fourier y muestreo | 48 | 11 | 0 | 5 | 32 |
| 6. Coseno y wavelets | 15 | 0 | 0 | 0 | 15 |
| 7. Filtros | 20 | 3 | 0 | 0 | 17 |
| 8. Registro | 1 | 1 | 0 | 0 | 0 |
| 9. Calibración | 9 | 0 | 0 | 1 | 8 |
| Total | 146 | 25 | 1 | 18 | 102 |

## Evidencia disponible

Los identificadores enlazan con archivos de la revisión inicial. Una referencia parcial muestra dónde se puede reutilizar el método.

| Clave | Código | Pruebas | Práctica |
| --- | --- | --- | --- |
| <a id="ref-pat"></a>PAT | [patterns.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/image_processing/adapters/patterns.py) | [test_patterns.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/tests/test_patterns.py) | [del-archivo-al-pixel.md](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/docs/del-archivo-al-pixel.md) |
| <a id="ref-rgb"></a>RGB | [color.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/image_processing/operations/color.py) | [test_color.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/tests/test_color.py) | [del-archivo-al-pixel.md](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/docs/del-archivo-al-pixel.md) |
| <a id="ref-gui"></a>GUI | [window.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/image_processing/app/window.py) | [test_window.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/tests/test_window.py) | [del-archivo-al-pixel.md](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/docs/del-archivo-al-pixel.md) |
| <a id="ref-int"></a>INT | [point.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/image_processing/operations/point.py) | [test_intensity.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/tests/test_intensity.py) | [intensidad.md](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/docs/intensidad.md) |
| <a id="ref-win"></a>WIN | [neighborhood.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/image_processing/operations/neighborhood.py) | [test_neighborhood.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/tests/test_neighborhood.py) | [vecindades.md](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/docs/vecindades.md) |
| <a id="ref-geo"></a>GEO | [geometry.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/image_processing/operations/geometry.py) | [test_geometry.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/tests/test_geometry.py) | [geometria.md](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/docs/geometria.md) |
| <a id="ref-con"></a>CON | [convolution.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/image_processing/operations/convolution.py) | [test_convolution.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/tests/test_convolution.py) | [convolucion.md](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/docs/convolucion.md) |
| <a id="ref-reg"></a>REG | [registration.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/image_processing/operations/registration.py) | [test_registration.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/tests/test_registration.py) | [registro.md](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/docs/registro.md) |
| <a id="ref-dft"></a>DFT | [fourier.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/image_processing/operations/fourier.py) | [test_fourier.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/tests/test_fourier.py) | [fourier.md](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/docs/fourier.md) |
| <a id="ref-ff"></a>FF | [frequency_filter.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/image_processing/operations/frequency_filter.py) | [test_frequency_filter.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/tests/test_frequency_filter.py) | [filtrado.md](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/docs/filtrado.md) |
| <a id="ref-esp"></a>ESP | [spatial_filter.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/image_processing/operations/spatial_filter.py) | [test_filtering.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/tests/test_filtering.py) | [filtrado.md](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/docs/filtrado.md) |
| <a id="ref-dep"></a>DEP | [depth.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/image_processing/operations/depth.py) | [test_depth.py](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/tests/test_depth.py) | [estereoscopia.md](https://github.com/marting07/image-processing/blob/005d19d5f605f41ee63d8d630990ef09a7860ab1/docs/estereoscopia.md) |

## 1. Imágenes y operadores

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 1.1 | 1 | Creación de Imágenes | 1B | Parcial | [PAT](#ref-pat) · [Verificado](#apartado-11) | Generar una matriz y explicar su traducción a píxeles. Completar PPM. |
| 1.1.1 | 1 | Manejo de colores RGB | 1B | Con evidencia | [RGB](#ref-rgb) · [Verificado](#apartado-111) | Separar y recomponer canales sin alterar ninguna muestra. |
| 1.1.2 | 3 | La escala de gris | 1B | Con evidencia | [RGB](#ref-rgb) · [Verificado](#apartado-112) | Verificar gris 85 para rojo puro y conservar grises neutros. |
| 1.1.3 | 3 | Formato PPM para imágenes | 1B | Pendiente | [Verificado](#apartado-113) | Interpretar P3 con comentarios y seis tripletas. Detectar datos truncados. |
| 1.1.4 | 4 | Interfase para desplegar imágenes en Java | 1B | Adaptado | [GUI](#ref-gui) · [Verificado](#apartado-114) | Mostrar la matriz en PyQt6 y verificar el píxel al ampliar. Registrar la equivalencia con Java. |
| 1.2 | 4 | Operadores Sobre imágenes | 1B | Con evidencia | [INT](#ref-int) · [WIN](#ref-win) · [Verificado](#apartado-12) | Comparar una operación puntual con otra que lee vecinos. |
| 1.2.1 | 4 | Operadores puntuales sobre Imágenes | 1B | Con evidencia | [INT](#ref-int) · [Verificado](#apartado-121) | Comprobar extremos del rango 10–50 y punto medio de la sigmoide. |
| 1.2.2 | 6 | Operadores de Ventana sobre imágenes | 1B | Con evidencia | [WIN](#ref-win) · [Verificado](#apartado-122) | Obtener nueve valores de 20 con una media 3 × 3 sobre un impulso de 180. |
| 1.3 | 7 | Transformaciones Geométricas | 5B | Parcial | [GEO](#ref-geo) · [Verificado](#apartado-13) | Completar log-polar y estimación a partir de puntos. |
| 1.3.1 | 7 | Transformación Afín | 5B | Con evidencia | [GEO](#ref-geo) · [Verificado](#apartado-131) | Componer giro y traslación y comprobar los centros resultantes. |
| 1.3.2 | 11 | Interpolación | 5B | Con evidencia | [GEO](#ref-geo) · [Verificado](#apartado-132) | Contrastar vecino y bilineal en índices fraccionarios y en la última fila. |
| 1.3.3 | 14 | Problemas con la transformación Afín | 5B | Parcial | [GEO](#ref-geo) · [Verificado](#apartado-133) | Comparar huecos del mapeo directo con el inverso en la matriz de 4 × 6. |
| 1.3.4 | 21 | Transformación Log Polar | 5B | Pendiente | [Verificado](#apartado-134) | Verificar que un giro desplaza el eje angular y definir el tratamiento del centro. |
| 1.3.5 | 24 | Transformación Proyectiva | 5B | Parcial | [GEO](#ref-geo) · [Verificado](#apartado-135) | Ya se aplica H. Estimarla a partir de correspondencias, documentar la SVD manual y rechazar degeneraciones. |

## 2. Procesamiento de señales

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 2.1 | 29 | Definiciones | 7B | Pendiente | — | Distinguir dominio, unidades, índice, amplitud y periodo de muestreo. |
| 2.2 | 30 | Señales básicas de tiempo continuo | 7B | Pendiente | — | Mostrar las cuatro señales con el mismo eje y distinguir función continua y muestras. |
| 2.2.1 | 30 | Señal sinusoidal | 7B | Pendiente | — | Predecir amplitud, periodo y fase. Comparar dos instantes conocidos. |
| 2.2.2 | 31 | Exponencial compleja | 7B | Pendiente | — | Verificar partes real e imaginaria y módulo unitario para exponente imaginario puro. |
| 2.2.3 | 32 | Función impulso unitario | 7B | Parcial | [PAT](#ref-pat) | Distinguir impulso de Dirac y delta discreta. Verificar masa unitaria. |
| 2.2.4 | 32 | Función escalón unitario | 7B | Pendiente | — | Fijar el valor en el origen y recuperar la delta discreta por diferencia. |
| 2.3 | 33 | Señales Periódicas | 7B | Pendiente | — | Verificar repetición y periodo fundamental, distinguiendo señales aperiódicas. |
| 2.3.1 | 34 | Ejemplos | 7B | Pendiente | — | Resolver las combinaciones de periodos con razones racionales e irracionales. |
| 2.3.2 | 36 | Ejemplo | 7B | Pendiente | — | Calcular el periodo discreto de un coseno con dos pasos de muestreo. |
| 2.4 | 36 | Señales pares e impares | 7B | Pendiente | — | Descomponer una secuencia en parte par e impar y recuperar la original. |
| 2.4.1 | 37 | Ejemplos | 7B | Pendiente | — | Probar valor nulo de una señal impar en cero y cancelación en intervalo simétrico. |

## 3. Sistemas

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 3.1 | 41 | Introducción | 7B | Pendiente | — | Describir entrada, operador, salida, condiciones iniciales y dominio. |
| 3.1.1 | 41 | Sistemas inversos | 7B | Pendiente | — | Recuperar una entrada por inversión y exhibir pérdida de información al saturar. |
| 3.1.2 | 42 | Sistemas causales | 7B | Pendiente | — | Usar entradas con pasado idéntico y futuro distinto para detectar anticipación. |
| 3.1.3 | 43 | Estabilidad | 7B | Pendiente | — | Justificar una cota de salida y construir un contraejemplo con acumulador. |
| 3.2 | 43 | Invariancia en el tiempo | 7B | Pendiente | — | Comparar desplazar antes y después del operador con bordes definidos. |
| 3.2.1 | 44 | Linealidad | 7B | Pendiente | — | Probar superposición para un filtro y refutarla para un umbral. |
| 3.3 | 44 | Ejemplos | 7B | Pendiente | — | Clasificar los cuatro casos con justificación analítica y contraejemplo cuando corresponda. |
| 3.3.1 | 44 | Ejemplo | 7B | Pendiente | — | Desplazar una primera diferencia y contrastar ambos resultados. |
| 3.3.2 | 45 | Ejemplo | 7B | Pendiente | — | Estudiar el efecto del límite inferior en la suma acumulada desplazada. |
| 3.3.3 | 45 | Ejemplo | 7B | Pendiente | — | Contrastar recurrencia y serie geométrica con estado inicial conocido. |
| 3.3.4 | 47 | Ejemplo | 7B | Pendiente | — | Verificar si la matriz conmuta con el operador de desplazamiento. |

## 4. Correlación y convolución

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 4.1 | 49 | Correlación | 7C | Parcial | [CON](#ref-con) | Implementar correlación 1D con convención de rezago y conjugación explícitas. |
| 4.1.1 | 50 | Propiedades | 7C | Pendiente | — | Intercambiar señales, comprobar inversión del rezago y efecto de trasladarlas. |
| 4.1.2 | 51 | Ejemplo | 7C | Pendiente | — | Localizar máximos en las repeticiones de la plantilla y distinguir empates. |
| 4.1.3 | 52 | Correlación en dos dimensiones | 7C | Con evidencia | [CON](#ref-con) | Verificar orientación de la plantilla asimétrica sobre un impulso. |
| 4.2 | 52 | Representación de señales en términos de impulsos | 7C | Parcial | [CON](#ref-con) | Reconstruir una secuencia arbitraria como suma ponderada de impulsos desplazados. |
| 4.3 | 53 | Convolución | 7C | Parcial | [CON](#ref-con) | Añadir la suma 1D con soporte completo y compararla con la versión 2D. |
| 4.3.1 | 53 | Propiedades | 7C | Parcial | [CON](#ref-con) | Probar conmutatividad, asociatividad, distributividad e invariancia sin recorte ni saturación. |
| 4.3.2 | 55 | Sucesión útil | 7C | Pendiente | — | Comparar suma geométrica directa y fórmula cerrada, incluyendo razón uno. |
| 4.3.3 | 57 | Ejemplos | 7C | Pendiente | — | Convolucionar exponenciales causales para bases iguales y distintas. |
| 4.4 | 59 | Convolución en dos dimensiones | 7C | Con evidencia | [CON](#ref-con) | Contrastar nueve productos inspeccionables con una suma manual 2D. |
| 4.5 | 59 | Núcleos Separables | 7C | Con evidencia | [CON](#ref-con) | Comparar media y binomial directos con dos pasadas usando el mismo borde. |
| 4.6 | 61 | Algunos núcleos interesantes | 7D | Parcial | [WIN](#ref-win) · [REG](#ref-reg) | Distinguir núcleos de suavizado y derivación por suma de pesos y respuesta a una rampa. |
| 4.6.1 | 61 | Suavizadores | 7D | Parcial | [WIN](#ref-win) | Agregar gaussiana espacial normalizada a caja y binomial. Comprobar separabilidad. |
| 4.6.2 | 64 | Derivadas | 7D | Parcial | [REG](#ref-reg) | Ampliar diferencias centrales a primera y segunda derivada, gaussianas y recurrencia de Hermite hasta orden seis. |
| 4.7 | 67 | Convolución con Imágenes Integrales | 7E | Pendiente | — | Comparar sumas rectangulares por cuatro accesos con suma directa, incluyendo los bordes. |
| 4.7.1 | 72 | Ejemplo | 7E | Pendiente | — | Rehacer la tabla de prefijos del ejemplo y contrastar la convolución de caja. |
| 4.8 | 73 | Respuesta de Sistemas lineales invariantes en el tiempo a exponenciales complejas | 7C | Pendiente | — | Verificar que una exponencial compleja conserva su frecuencia y medir ganancia y fase. |

## 5. Fourier y muestreo

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 5.1 | 75 | Representación de señales periódicas | 8B | Pendiente | — | Reconstruir un periodo por suma de armónicos y comprobar ortogonalidad. |
| 5.2 | 76 | Cálculo de la Transformada Discreta de Fourier | 8B | Con evidencia | [DFT](#ref-dft) | Comprobar la suma directa sobre un vector representado por una fila. |
| 5.2.1 | 78 | Implementación de la Transformada de Fourier | 8B | Con evidencia | [DFT](#ref-dft) | Revisar signo de las raíces y normalización de la inversa. |
| 5.2.2 | 80 | Ejemplo | 8B | Pendiente | — | Reproducir los coeficientes 7, −3i, −3 y 3i del vector de cuatro muestras. |
| 5.2.3 | 80 | Ejemplo | 8B | Pendiente | — | Descomponer y reconstruir el pulso periódico de nueve muestras. |
| 5.3 | 82 | Transformada Rápida de Fourier | 8B | Con evidencia | [DFT](#ref-dft) | Contrastar radix 2 con la suma directa para longitudes compatibles. |
| 5.3.1 | 84 | Ejemplo | 8B | Pendiente | — | Desglosar las mariposas del ejemplo de ocho muestras y contrastarlas con la DFT. |
| 5.3.2 | 85 | Complejidad | 8B | Pendiente | — | Contar operaciones al duplicar N y explicar N² frente a N log₂ N. |
| 5.3.3 | 85 | Implementación | 8B | Con evidencia | [DFT](#ref-dft) | Verificar caso base, combinación par e impar y validación de tamaños. |
| 5.4 | 88 | Transformada de Fourier de algunas funciones interesantes | 8B | Parcial | [DFT](#ref-dft) | Completar pares analíticos, incluyendo el efecto de observar un intervalo finito. |
| 5.4.1 | 88 | Exponencial Compleja | 8B | Pendiente | — | Situar el pico de una exponencial compleja en su índice entero. |
| 5.4.2 | 88 | Función seno | 8B | Pendiente | — | Verificar dos picos imaginarios opuestos para un seno alineado con la rejilla. |
| 5.4.3 | 89 | Función coseno | 8B | Pendiente | — | Verificar dos picos reales iguales para un coseno fuera de continua y Nyquist. |
| 5.4.4 | 89 | Función impulso unitario | 8B | Con evidencia | [DFT](#ref-dft) | Comprobar magnitud plana y fase de un impulso desplazado. |
| 5.4.5 | 90 | Constante | 8B | Con evidencia | [DFT](#ref-dft) | Una constante solo aporta continua con amplitud N por el valor de la muestra. |
| 5.4.6 | 90 | Escalón Unitario | 8B | Pendiente | — | Calcular la DFT del escalón truncado y tratar por separado la continua. |
| 5.4.7 | 91 | Caja | 8B | Pendiente | — | Comparar el pulso rectangular con la suma geométrica y localizar sus ceros. |
| 5.4.8 | 92 | Ejemplos | 8B | Pendiente | — | Reproducir las gráficas con fase y magnitud. Explicar la fuga espectral. |
| 5.5 | 95 | Propiedades de la Transformada Discreta de Fourier | 8B | Parcial | [DFT](#ref-dft) · [FF](#ref-ff) | Completar una prueba por propiedad indicando soporte, convención y factores de escala. |
| 5.5.1 | 95 | Periodicidad | 8B | Pendiente | — | Comparar el coeficiente k con k más N por suma directa. |
| 5.5.2 | 97 | Linealidad | 8B | Pendiente | — | Verificar la transformada de una combinación lineal compleja. |
| 5.5.3 | 97 | Desplazamiento en tiempo | 8B | Parcial | [DFT](#ref-dft) | Generalizar el impulso a un corrimiento circular arbitrario y comprobar su rampa de fase. |
| 5.5.4 | 98 | Desplazamiento en frecuencia | 8B | Pendiente | — | Modular por una exponencial y verificar la permutación circular del espectro. |
| 5.5.5 | 98 | Conjugación | 8B | Pendiente | — | Contrastar conjugación temporal con conjugación e inversión espectral. |
| 5.5.6 | 99 | Inversión en Tiempo | 8B | Pendiente | — | Verificar inversión circular de índices, incluido el origen. |
| 5.5.7 | 99 | Escalamiento en tiempo | 8B | Pendiente | — | Distinguir reindexado invertible módulo N de diezmado con solapamiento. |
| 5.5.8 | 100 | Convolución | 8B | Con evidencia | [FF](#ref-ff) · [ESP](#ref-esp) | Comparar convolución circular directa y producto espectral bajo borde periódico. |
| 5.5.9 | 101 | Multiplicación | 8B | Pendiente | — | Contrastar producto puntual con convolución circular espectral dividida por N. |
| 5.5.10 | 102 | Diferenciación en Tiempo | 8B | Pendiente | — | Comparar la diferencia periódica con su multiplicador espectral exacto. |
| 5.5.11 | 103 | Diferenciación en Frecuencia | 8B | Pendiente | — | Derivar el espectro continuo en frecuencia de una secuencia finita y contrastar con diferencias pequeñas. |
| 5.5.12 | 103 | Propiedades de Simetría de la transformada de Fourier | 8B | Parcial | [DFT](#ref-dft) | Verificar simetría hermítica para datos reales y los índices autoconjugados. |
| 5.5.13 | 104 | Relación de Parseval | 8B | Con evidencia | [DFT](#ref-dft) | Comprobar igualdad de energías al dividir la espectral por el número de muestras. |
| 5.5.14 | 105 | Resumen de Propiedades | 8B | Pendiente | — | Vincular cada identidad a una prueba y anotar restricciones y normalización. |
| 5.6 | 106 | Transformada discreta de Fourier en Dos dimensiones | 8B | Con evidencia | [DFT](#ref-dft) | Verificar ejes y signo en una matriz rectangular, incluida su inversa. |
| 5.6.1 | 107 | Ejemplo | 8B | Parcial | [DFT](#ref-dft) | Reproducir la matriz del ejemplo por renglones y columnas y mostrar el paso intermedio. |
| 5.7 | 108 | Implementación de la Transformada Discreta de Fourier en 2D | 8B | Con evidencia | [DFT](#ref-dft) | Contrastar DFT y FFT separables con datos complejos y medir el error de reconstrucción. |
| 5.7.1 | 111 | Ejemplo | 8B | Pendiente | — | Predecir las dos coordenadas espectrales de un coseno bidimensional. |
| 5.7.2 | 111 | Ejemplo | 8B | Pendiente | — | Generar filas desplazadas con semilla fija y explicar la recta espectral diagonal. |
| 5.8 | 113 | Convolución utilizando TF | 8B | Con evidencia | [FF](#ref-ff) · [ESP](#ref-esp) | Comparar la suma espacial y el producto espectral con igual extensión e índices. |
| 5.9 | 114 | Teorema del Muestreo para señales discretas | 8C | Pendiente | — | Comparar espectros antes y después de diezmar con y sin prefiltro. |
| 5.9.1 | 115 | Teorema del muestreo de Nyquist | 8C | Pendiente | — | Ensayar por encima, en el límite y por debajo de dos veces la frecuencia máxima. Variar la fase. |
| 5.9.2 | 117 | Transformada Discreta de Fourier de un tren de Pulso | 8C | Pendiente | — | Predecir espaciado y escala de las líneas de un tren periódico de pulsos. |
| 5.10 | 119 | Teorema del Muestreo señales continuas | 8C | Pendiente | — | Justificar la separación de réplicas espectrales para una señal limitada en banda. |
| 5.10.1 | 120 | Transformada de Fourier de una señal periódica | 8C | Pendiente | — | Relacionar coeficientes de serie con líneas espectrales y sus unidades. |
| 5.10.2 | 121 | Transformada de Fourier de un Tren de Pulsos | 8C | Pendiente | — | Calcular el periodo recíproco del tren de impulsos y distinguirlo de la DFT finita. |
| 5.10.3 | 123 | Señal Muestreada en el Tiempo | 8C | Pendiente | — | Mostrar cómo se superponen réplicas al aumentar el intervalo de muestreo. |
| 5.10.4 | 124 | Integración de la señal continua | 8C | Pendiente | — | Interpolar mediante sinc truncada y verificar las muestras originales. |
| 5.10.5 | 125 | Ejemplos | 8C | Pendiente | — | Medir error entre muestras al cambiar la frecuencia y el ancho de truncamiento. |

## 6. Coseno y wavelets

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 6.1 | 129 | Transformada Coseno a partir de la Transformada de Fourier | 8D | Pendiente | — | Derivar la transformada coseno por extensión par y contrastarla con la suma explícita. |
| 6.1.1 | 131 | Transformada Inversa | 8D | Pendiente | — | Deshacer la extensión y verificar amplitud y extremos del vector. |
| 6.1.2 | 132 | Ejemplo | 8D | Pendiente | — | Rehacer la comparación del ejemplo entre Fourier de la extensión y coseno del original. |
| 6.2 | 132 | Definición de la DCT | 8D | Pendiente | — | Construir las bases de cosenos con pesos y convención de normalización explícitos. |
| 6.2.1 | 134 | Transformada Coseno Inversa | 8D | Pendiente | — | Verificar la inversa para vectores constantes y no simétricos. |
| 6.2.2 | 136 | Transformadas Coseno Utilizadas | 8D | Pendiente | — | Comparar tipos I a IV y comprobar sus pares inversos y factores. |
| 6.2.3 | 136 | Ejemplo de aplicación | 8D | Pendiente | — | Filtrar la sinusoidal con ruido reproducible y medir el error antes y después. |
| 6.2.4 | 137 | Transformada Discreta Coseno en dos Dimensiones | 8D | Pendiente | — | Comparar suma 2D directa con dos pasadas 1D sobre una matriz rectangular. |
| 6.2.5 | 138 | Compresión de Imágenes utilizando TDC | 8D | Pendiente | — | Variar los coeficientes retenidos en bloques y medir error y proporción retenida. |
| 6.3 | 139 | Transformada Wavelet | 8E | Pendiente | — | Separar aproximación y detalle mediante filtros de análisis y submuestreo. |
| 6.3.1 | 141 | Ejemplo | 8E | Pendiente | — | Resolver las ocho muestras con semisuma y semidiferencia. Registrar la discrepancia final 10/16 entre texto y tabla. |
| 6.3.2 | 141 | Antitransformada Wavelet | 8E | Pendiente | — | Invertir cada nivel y reconstruir incluso un impulso en el extremo. |
| 6.3.3 | 142 | Transformada Wavelet para compresión de señales | 8E | Pendiente | — | Umbralizar detalles y medir error de reconstrucción frente a coeficientes retenidos. |
| 6.3.4 | 142 | Transformada Wavelet en dos dimensiones | 8E | Pendiente | — | Verificar las cuatro subbandas con franjas horizontales y verticales. |
| 6.3.5 | 146 | Ejemplo de compresión de Imágenes | 8E | Pendiente | — | Comparar máscaras y niveles sobre Lena local y una matriz de referencia sintética. |

## 7. Filtros

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 7.1 | 149 | Filtros Pasa bajas | 9B | Con evidencia | [FF](#ref-ff) · [ESP](#ref-esp) | Preservar una constante bajo borde periódico y medir atenuación sobre un tono. |
| 7.2 | 151 | Filtros Pasa Altas | 9B | Con evidencia | [FF](#ref-ff) · [ESP](#ref-esp) | Anular la continua y reconstruir la entrada al sumar las bandas sin cuantizar. |
| 7.3 | 152 | Filtro pasa bajas Butterworth | 9B | Con evidencia | [FF](#ref-ff) | Comprobar ganancia 0,5 en el corte con la convención del laboratorio y variar el orden. |
| 7.4 | 153 | Filtros de pasa banda | 9B | Pendiente | — | Aislar el tono central de una mezcla de tres tonos. |
| 7.4.1 | 154 | Ejemplo | 9B | Pendiente | — | Desplazar una gaussiana y contrastar frecuencia central y ancho de banda. |
| 7.5 | 155 | Filtro de Gabor | 9B | Pendiente | — | Construir las partes real e imaginaria de una gaussiana modulada y verificar sintonía. |
| 7.5.1 | 156 | Filtro de Gabor en dos dimensiones | 9B | Pendiente | — | Distinguir orientaciones de franjas y comparar cálculo directo con separable. |
| 7.6 | 159 | Filtro de Wiener | 9C | Pendiente | — | Restaurar una degradación conocida con ruido fijo. Proteger ceros del denominador y medir error. |
| 7.7 | 162 | Cómo entonar un filtro | 9B | Pendiente | — | Convertir Hz a índices de DFT y ciclos por píxel a índices por eje. |
| 7.7.1 | 162 | Ejemplo | 9B | Pendiente | — | Recuperar el tono de 100 Hz y mostrar cómo cambia su índice al variar el muestreo. |
| 7.8 | 163 | Filtro Elimina Banda | 9B | Pendiente | — | Suprimir la interferencia elegida y conservar una frecuencia de control. |
| 7.9 | 164 | Filtro de Mediana | 9D | Pendiente | — | Inyectar sal y pimienta con semilla fija y comparar mediana manual y media. |
| 7.10 | 166 | Filtro Binario | 9D | Pendiente | — | Validar dilatación, erosión, apertura y cierre sobre máscaras binarias con borde explícito. |
| 7.11 | 167 | Filtro de Membrana | 9E | Pendiente | — | Plantear fidelidad y suavidad. Comparar energía inicial y final a distintos pesos. |
| 7.11.1 | 167 | Probabilidad de un evento | 9E | Pendiente | — | Calcular frecuencias relativas y verificar normalización. |
| 7.11.2 | 168 | Probabilidad condicional | 9E | Pendiente | — | Verificar una tabla condicional y tratar el condicionante de probabilidad cero. |
| 7.11.3 | 169 | Independencia | 9E | Pendiente | — | Comprobar factorización conjunta en casos independientes y dependientes. |
| 7.11.4 | 169 | Regla de Bayes | 9E | Pendiente | — | Reconstruir una posterior con priori y verosimilitud y comprobar la suma. |
| 7.11.5 | 169 | Estimador de máxima verosimilitud | 9E | Pendiente | — | Comparar el máximo de una verosimilitud gaussiana con la media muestral. Distinguir ML y MAP. |
| 7.11.6 | 171 | Interpretación del filtro de Membrana en el dominio de la Frecuencia | 9E | Pendiente | — | Con borde periódico, comparar la solución espectral y el residuo de la ecuación espacial. |

## 8. Registro

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 8.1 | 175 | Registro | 10B | Con evidencia | [REG](#ref-reg) | Estimar una transformación afín conocida con Gauss–Newton y Levenberg–Marquardt. Medir error y falta de textura. |

## 9. Calibración

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 9.1 | 181 | El modelo de cámara pinhole | 11B | Parcial | [DEP](#ref-dep) | Derivar la proyección 3D a 2D y conectarla con la profundidad por disparidad. Tratar Z nula. |
| 9.2 | 183 | Cámaras CCD | 11B | Pendiente | — | Explicar la discretización del sensor CCD y convertir tamaño físico a coordenadas de píxel. |
| 9.3 | 183 | Propiedades de la cámara Proyectiva | 11B | Pendiente | — | Verificar invariancia ante escala homogénea no nula y tratar puntos en el infinito. |
| 9.4 | 184 | Calibración de Cámaras a partir de puntos correspondientes | 11B | Pendiente | — | Estimar la cámara desde correspondencias conocidas y evaluar puntos reservados. |
| 9.4.1 | 184 | Centro de la Cámara | 11B | Pendiente | — | Recuperar el centro homogéneo de cámara y comprobar que su proyección es el vector nulo. |
| 9.4.2 | 184 | Descomposición RQ | 11B | Pendiente | — | Implementar RQ por rotaciones y comprobar triangularidad, ortogonalidad y signos. |
| 9.4.3 | 185 | Ejemplo | 11B | Pendiente | — | Reproducir la matriz de la página 185 y acotar el residuo del producto RQ. |
| 9.4.4 | 186 | Cálculo del modelo utilizando puntos 3D - 2D | 11B | Pendiente | — | Construir el sistema 3D–2D normalizado y detectar rango insuficiente y configuraciones degeneradas. |
| 9.4.5 | 187 | Ejemplo | 11B | Pendiente | — | Reproyectar las correspondencias del ejemplo y medir el error en píxeles tras deshomogeneizar. |

## Seguimiento 1B

[PR #18](https://github.com/marting07/image-processing/pull/18) · [Revisión probada 61bee54](https://github.com/marting07/image-processing/commit/61bee542b4240a2f6fe56a8173b683874a3ce3cf) · [Comandos de reproducción](representacion.md#repetir-las-comprobaciones)

Se comprobaron los ocho criterios de representación con imágenes sintéticas,
igualdad exacta después de cuantizar y la convención de redondeo de la
[práctica](representacion.md). Pasaron las 30 pruebas dirigidas y las
289 de la suite local con Qt sin pantalla a 1× y 2×. Los resultados
observados coincidieron con los esperados en cada caso. Se conservan los
estados iniciales de la tabla y los recuentos de partida.

<a id="apartado-11"></a>

### 1.1 · Muestra y matriz

Parcial → **Verificado**. El recorte de hasta 3 × 2 reprodujo exactamente las tripletas del centro y de las cuatro esquinas de una vista invertida. Se verificó también el texto P3 de la matriz de seis colores.

[Muestra y matriz](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/image_processing/lab/representation.py) · [test_center_and_corners_in_reversed_read_only_view](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/tests/test_rgb_patch.py#L25) · [test_example_and_canonical_text](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/tests/test_rgb_patch.py#L12) · [Experimento](representacion.md#a-tomar-una-muestra-de-la-imagen)

<a id="apartado-111"></a>

### 1.1.1 · Canales

Con evidencia → **Verificado**. Los tres planos extraídos coincidieron con los esperados. La recomposición recuperó las 18 muestras RGB sin cambios.

[Canales](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/image_processing/operations/color.py) · [test_rgb_round_trip_and_equal_gray_for_distinct_colors](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/tests/test_representation.py#L13) · [Experimento](representacion.md#c-verificar-el-visor-y-los-canales)

<a id="apartado-112"></a>

### 1.1.2 · Gris

Con evidencia → **Verificado**. El rojo puro y (30, 90, 135) dieron 85. Los neutros 0, 127, 128 y 255 conservaron su valor.

[Gris](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/image_processing/operations/color.py) · [test_rgb_round_trip_and_equal_gray_for_distinct_colors](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/tests/test_representation.py#L13) · [Experimento](representacion.md#c-verificar-el-visor-y-los-canales)

<a id="apartado-113"></a>

### 1.1.3 · Lector P3

Pendiente → **Verificado**. Se recuperaron los seis píxeles en orden RGB con comentarios y separadores mixtos. Se rechazaron datos truncados y sobrantes. La sesión y el resultado anterior sobrevivieron al rechazo.

[Lector P3](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/image_processing/adapters/ppm.py) · [test_six_rgb_triplets](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/tests/test_ppm.py#L14) · [test_missing_extra_and_invalid_samples](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/tests/test_ppm.py#L55) · [test_truncated_file_preserves_experiment](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/tests/test_representation_window.py#L113) · [Experimento](representacion.md#b-leer-las-seis-tripletas)

<a id="apartado-114"></a>

### 1.1.4 · Visor PyQt6

Adaptado → **Verificado**. A 32× se seleccionaron los seis centros y coincidieron las seis coordenadas y colores. Se comprobó en PyQt6 la función de visualización del ejemplo Java.

[Visor PyQt6](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/image_processing/app/window.py) · [test_six_pixels_at_zoom_match_inspector](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/tests/test_representation_window.py#L43) · [Lienzo](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/image_processing/app/canvas.py) · [Experimento](representacion.md#c-verificar-el-visor-y-los-canales)

<a id="apartado-12"></a>

### 1.2 · Operadores

Con evidencia → **Verificado**. Ante el mismo impulso, la sigmoide con β = 10 produjo 251 solo en el centro y la media afectó nueve posiciones. La sigmoide seguida de media dio nueve valores de 28. El orden inverso dio todo cero.

[Operadores](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/image_processing/adapters/jobs.py) · [test_point_and_window_support_and_order_on_one_impulse](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/tests/test_representation.py#L45) · [Puntual](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/image_processing/operations/point.py) · [Ventana](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/image_processing/operations/neighborhood.py) · [Experimento](representacion.md#d-comparar-un-punto-y-una-ventana)

<a id="apartado-121"></a>

### 1.2.1 · Rango y sigmoide

Con evidencia → **Verificado**. El rango llevó 0 y 255 a 10 y 50. El punto medio 127,5 se redondeó a 128 con β = 0. Con β = 100 las entradas 127 y 128 dieron 103 y 152.

[Rango y sigmoide](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/image_processing/operations/point.py) · [test_range_and_sigmoid_on_the_same_gray_levels](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/tests/test_representation.py#L34) · [test_sigmoid_endpoints_and_center](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/tests/test_intensity.py#L99) · [Experimento](representacion.md#d-comparar-un-punto-y-una-ventana)

<a id="apartado-122"></a>

### 1.2.2 · Media

Con evidencia → **Verificado**. El impulso de 180 en 5 × 5 produjo nueve valores centrales de 20 al aplicar una media 3 × 3 con borde cero. Las otras 16 posiciones conservaron cero.

[Media](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/image_processing/operations/neighborhood.py) · [test_point_and_window_support_and_order_on_one_impulse](https://github.com/marting07/image-processing/blob/61bee542b4240a2f6fe56a8173b683874a3ce3cf/tests/test_representation.py#L45) · [Experimento](representacion.md#d-comparar-un-punto-y-una-ventana)

**Pendientes.** Ninguno de los ocho controles de 1B queda abierto.
La práctica limita la edición a una copia de hasta seis tripletas y la
lectura a P3 ASCII. El siguiente bloque, 5B, empieza en el apartado 1.3.
Los selectores de archivos de Registro y Estéreo reutilizan el lector
sin cambiar sus algoritmos ni la cobertura de sus apartados.

## Seguimiento 5B

[PR #19](https://github.com/marting07/image-processing/pull/19) · [Revisión probada c485117](https://github.com/marting07/image-processing/commit/c4851179036f028b1ed0a40654693334df63255f) · [Comandos de reproducción](geometria-5b.md) · [Recorrido con Ondas RGB](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/validation/reference.py)

Se comprobaron los seis criterios con datos sintéticos. Pasaron las 32
pruebas específicas y las 321 de la suite local en Qt a 1× y 2×.
Se conserva la columna de estado inicial y se indica el estado vigente
en los enlaces de evidencia. Cada resultado coincide con la predicción
de la práctica, con igualdad exacta para los bytes.

<a id="apartado-13"></a>

### 1.3 · Transformaciones geométricas

Parcial → **Verificado**. La práctica integra el mapeo, la vuelta log-polar y la estimación por puntos. Al encadenar se conservó exactamente la matriz elegida sin marcas. Cerrar o cancelar preservó la entrada y el resultado. Las comprobaciones numéricas se desglosan a continuación.

[Prácticas](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/image_processing/lab/mappings.py) · [Interfaz](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/image_processing/app/mapping_dialog.py) · [test_coverage_and_explicit_chaining_without_marks](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_mapping_window.py#L57) · [test_polar_view_matches_selected_output](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_mapping_window.py#L93) · [test_cancel_and_close_preserve_previous_result](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_mapping_window.py#L169) · [Experimento](geometria-5b.md#coordenadas-y-composición)

<a id="apartado-131"></a>

### 1.3.1 · Transformación afín

Con evidencia → **Verificado**. En 5 × 3, giro horario de 90° seguido de traslación (1, −1) llevó (2, 1) a (3, 0) y (3, 1) a (3, 1). Al invertir el orden, el centro llegó a (3, 2). Ambos recorridos coincidieron en el primer caso.

[Composición](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/image_processing/operations/matrix.py) · [test_rotation_followed_by_translation](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_forward.py#L14) · [Experimento](geometria-5b.md#coordenadas-y-composición)

<a id="apartado-132"></a>

### 1.3.2 · Interpolación

Con evidencia → **Verificado**. En la rampa 2 × 2, vecino dio 20 tanto en (0.25, 0.5) como en (0.25, 1). Bilineal dio 12.5 y 22.5 antes de cuantizar, y 13 y 23 después. Se verificó el borde sin extrapolar.

[Remuestreo](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/image_processing/operations/geometry.py) · [test_fractional_samples_and_last_row](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_forward.py#L28) · [Experimento](geometria-5b.md#interpolación)

<a id="apartado-133"></a>

### 1.3.3 · Problemas del recorrido directo

Parcial → **Verificado**. La escala 1.5 respecto del origen en 4 × 6 dejó 12 huecos, 12 orígenes fuera y cero colisiones con piso y con vecino. El inverso dio soporte a 24 destinos. Las 24 sumas bilineales coincidieron con 1 + 4y + 2x/3 dentro de 10⁻⁹. Seleccionar una celda conservó intacto el centro del dígito a 1× y 2×. La práctica explica la lectura de ejes del cuadro 1.2.

[Directo](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/image_processing/operations/forward.py) · [Inverso](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/image_processing/operations/geometry.py) · [test_calderon_scale_about_origin](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_forward.py#L37) · [test_rgb_collisions_count_destinations_and_preserve_black](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_forward.py#L77) · [test_tiny_example_and_rounding](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_mapping_window.py#L75) · [Visor](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/image_processing/app/map_canvas.py) · [test_selection_keeps_center_of_number_readable](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_mapping_window.py#L182) · [Experimento](geometria-5b.md#directo-e-inverso)

<a id="apartado-134"></a>

### 1.3.4 · Log-polar

Pendiente → **Verificado**. Un giro horario de 90° desplazó exactamente dos de ocho filas con ambos interpoladores. Se reservó la columna cero para el centro. El cruce periódico dio 120 por interpolación y 60 por vecino. Las 21 parejas del cuadro 1.3 se cotejaron con las fórmulas a 10⁻¹⁰ y la vuelta a 10⁻⁹ px. La práctica documenta la discrepancia impresa en (4, 2).

[Rejilla y vuelta](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/image_processing/operations/log_polar.py) · [test_table_1_3](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_log_polar.py#L13) · [test_quarter_turn_shifts_rows](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_log_polar.py#L25) · [test_center_and_black_background](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_log_polar.py#L47) · [test_seam_between_last_and_first_row](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_log_polar.py#L37) · [Experimento](geometria-5b.md#log-polar)

<a id="apartado-135"></a>

### 1.3.5 · Transformación proyectiva

Parcial → **Verificado**. En tres puntos reservados el RMSE fue 4.12 × 10⁻¹⁴ px con cuatro pares exactos (límite 10⁻¹¹) y 0.01651 px con ocho perturbados (límite 0.08). Se rechazaron repeticiones, colinealidad e inestabilidad en los dos planos. Desplazar 4 px uno de dos puntos reservados produjo √8 px sin alterar H.

[DLT](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/image_processing/operations/homography.py) · [Jacobi](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/image_processing/operations/nullspace.py) · [test_four_exact_pairs_predict_other_points](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_homography.py#L40) · [test_overdetermined_noisy_pairs](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_homography.py#L47) · [test_degenerate_configurations_in_either_plane](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_homography.py#L72) · [test_reserve_changes_only_validation_and_transfers_matrix](https://github.com/marting07/image-processing/blob/c4851179036f028b1ed0a40654693334df63255f/tests/test_mapping_window.py#L110) · [Experimento](geometria-5b.md#homografía-por-puntos)

**Pendientes y límites.** No quedan criterios de cierre abiertos en 1.3–1.3.5.
La reconstrucción log-polar admite pérdida y la DLT requiere correspondencias
manuales. La futura calibración 3D–2D de 11B podrá reutilizar Jacobi.
No se modifica su cobertura ni la del registro paramétrico. La siguiente
comprobación corresponde a señales y sistemas en 7B.
