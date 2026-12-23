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

## Revisión completa antes de la etapa 12

23 de diciembre de 2026 · revisión probada [fd8acc0](https://github.com/marting07/image-processing/commit/fd8acc06653ce7f98d6f793d37eef5a072c9c65b), tras la PR #37.

Las 146 filas tienen registro **Verificado**. No quedan apartados parciales ni pendientes. Se siguieron los cuatro criterios de la [hoja de ruta](../ROADMAP.md#cómo-decidir-cuándo-retomar-la-etapa-12).

| Criterio | Comprobación | Resultado |
| --- | --- | --- |
| Filas y ejemplos | Cotejar identificadores y páginas con el índice de los apuntes. Leer cada control de cierre junto a su registro. | Coinciden las 146 entradas. Cada registro responde a su control y declara sus límites. |
| Evidencia enlazada | Resolver los enlaces internos y al repositorio, con su revisión, línea y ancla. Buscar en main las pruebas citadas. | Sin enlaces rotos. Todas las pruebas citadas siguen en main. |
| Cálculo propio | Buscar en `image_processing` rutinas numéricas de biblioteca (`numpy.linalg`, `numpy.fft`, convolución, mediana) e importaciones de Qt fuera de la interfaz. | Ninguna rutina. Qt solo aparece en `app`, el arranque y la conversión de imágenes. |
| Datos | Buscar imágenes versionadas. | Ninguna. La evidencia pública es sintética o procede de los ejemplos impresos. |
| Ejecución | `python -B -m unittest discover -s tests -v` y `python -B -m validation.reference` con Python 3.13 y Qt sin pantalla. Estado de CI en la misma revisión. | 750 pruebas correctas. Recorrido completo con Ondas RGB. `unittest` y CodeQL en verde. |

Los registros enlazan el código de la revisión en la que se cerró cada bloque. Los avisos de pausa que contienen describen la situación de esa fecha. Esta revisión no repitió el recorrido con Lena local ni la inspección visual en macOS.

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
| 2.1 | 29 | Definiciones | 7B | Pendiente | [Verificado](#apartado-21) | Distinguir dominio, unidades, índice, amplitud y periodo de muestreo. |
| 2.2 | 30 | Señales básicas de tiempo continuo | 7B | Pendiente | [Verificado](#apartado-22) | Mostrar las cuatro señales con el mismo eje y distinguir función continua y muestras. |
| 2.2.1 | 30 | Señal sinusoidal | 7B | Pendiente | [Verificado](#apartado-221) | Predecir amplitud, periodo y fase. Comparar dos instantes conocidos. |
| 2.2.2 | 31 | Exponencial compleja | 7B | Pendiente | [Verificado](#apartado-222) | Verificar partes real e imaginaria y módulo unitario para exponente imaginario puro. |
| 2.2.3 | 32 | Función impulso unitario | 7B | Parcial | [PAT](#ref-pat) · [Verificado](#apartado-223) | Distinguir impulso de Dirac y delta discreta. Verificar masa unitaria. |
| 2.2.4 | 32 | Función escalón unitario | 7B | Pendiente | [Verificado](#apartado-224) | Fijar el valor en el origen y recuperar la delta discreta por diferencia. |
| 2.3 | 33 | Señales Periódicas | 7B | Pendiente | [Verificado](#apartado-23) | Verificar repetición y periodo fundamental, distinguiendo señales aperiódicas. |
| 2.3.1 | 34 | Ejemplos | 7B | Pendiente | [Verificado](#apartado-231) | Resolver las combinaciones de periodos con razones racionales e irracionales. |
| 2.3.2 | 36 | Ejemplo | 7B | Pendiente | [Verificado](#apartado-232) | Calcular el periodo discreto de un coseno con dos pasos de muestreo. |
| 2.4 | 36 | Señales pares e impares | 7B | Pendiente | [Verificado](#apartado-24) | Descomponer una secuencia en parte par e impar y recuperar la original. |
| 2.4.1 | 37 | Ejemplos | 7B | Pendiente | [Verificado](#apartado-241) | Probar valor nulo de una señal impar en cero y cancelación en intervalo simétrico. |

## 3. Sistemas

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 3.1 | 41 | Introducción | 7B | Pendiente | [Verificado](#apartado-31) | Describir entrada, operador, salida, condiciones iniciales y dominio. |
| 3.1.1 | 41 | Sistemas inversos | 7B | Pendiente | [Verificado](#apartado-311) | Recuperar una entrada por inversión y exhibir pérdida de información al saturar. |
| 3.1.2 | 42 | Sistemas causales | 7B | Pendiente | [Verificado](#apartado-312) | Usar entradas con pasado idéntico y futuro distinto para detectar anticipación. |
| 3.1.3 | 43 | Estabilidad | 7B | Pendiente | [Verificado](#apartado-313) | Justificar una cota de salida y construir un contraejemplo con acumulador. |
| 3.2 | 43 | Invariancia en el tiempo | 7B | Pendiente | [Verificado](#apartado-32) | Comparar desplazar antes y después del operador con bordes definidos. |
| 3.2.1 | 44 | Linealidad | 7B | Pendiente | [Verificado](#apartado-321) | Probar superposición para un filtro y refutarla para un umbral. |
| 3.3 | 44 | Ejemplos | 7B | Pendiente | [Verificado](#apartado-33) | Clasificar los cuatro casos con justificación analítica y contraejemplo cuando corresponda. |
| 3.3.1 | 44 | Ejemplo | 7B | Pendiente | [Verificado](#apartado-331) | Desplazar una primera diferencia y contrastar ambos resultados. |
| 3.3.2 | 45 | Ejemplo | 7B | Pendiente | [Verificado](#apartado-332) | Estudiar el efecto del límite inferior en la suma acumulada desplazada. |
| 3.3.3 | 45 | Ejemplo | 7B | Pendiente | [Verificado](#apartado-333) | Contrastar recurrencia y serie geométrica con estado inicial conocido. |
| 3.3.4 | 47 | Ejemplo | 7B | Pendiente | [Verificado](#apartado-334) | Verificar si la matriz conmuta con el operador de desplazamiento. |

## 4. Correlación y convolución

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 4.1 | 49 | Correlación | 7C | Parcial | [CON](#ref-con) · [Verificado](#apartado-41) | Implementar correlación 1D con convención de rezago y conjugación explícitas. |
| 4.1.1 | 50 | Propiedades | 7C | Pendiente | [Verificado](#apartado-411) | Intercambiar señales, comprobar inversión del rezago y efecto de trasladarlas. |
| 4.1.2 | 51 | Ejemplo | 7C | Pendiente | [Verificado](#apartado-412) | Localizar máximos en las repeticiones de la plantilla y distinguir empates. |
| 4.1.3 | 52 | Correlación en dos dimensiones | 7C | Con evidencia | [CON](#ref-con) · [Verificado](#apartado-413) | Verificar orientación de la plantilla asimétrica sobre un impulso. |
| 4.2 | 52 | Representación de señales en términos de impulsos | 7C | Parcial | [CON](#ref-con) · [Verificado](#apartado-42) | Reconstruir una secuencia arbitraria como suma ponderada de impulsos desplazados. |
| 4.3 | 53 | Convolución | 7C | Parcial | [CON](#ref-con) · [Verificado](#apartado-43) | Añadir la suma 1D con soporte completo y compararla con la versión 2D. |
| 4.3.1 | 53 | Propiedades | 7C | Parcial | [CON](#ref-con) · [Verificado](#apartado-431) | Probar conmutatividad, asociatividad, distributividad e invariancia sin recorte ni saturación. |
| 4.3.2 | 55 | Sucesión útil | 7C | Pendiente | [Verificado](#apartado-432) | Comparar suma geométrica directa y fórmula cerrada, incluyendo razón uno. |
| 4.3.3 | 57 | Ejemplos | 7C | Pendiente | [Verificado](#apartado-433) | Convolucionar exponenciales causales para bases iguales y distintas. |
| 4.4 | 59 | Convolución en dos dimensiones | 7C | Con evidencia | [CON](#ref-con) · [Verificado](#apartado-44) | Contrastar nueve productos inspeccionables con una suma manual 2D. |
| 4.5 | 59 | Núcleos Separables | 7C | Con evidencia | [CON](#ref-con) · [Verificado](#apartado-45) | Comparar media y binomial directos con dos pasadas usando el mismo borde. |
| 4.6 | 61 | Algunos núcleos interesantes | 7D | Parcial | [WIN](#ref-win) · [REG](#ref-reg) · [Verificado](#apartado-46) | Distinguir núcleos de suavizado y derivación por suma de pesos y respuesta a una rampa. |
| 4.6.1 | 61 | Suavizadores | 7D | Parcial | [WIN](#ref-win) · [Verificado](#apartado-461) | Agregar gaussiana espacial normalizada a caja y binomial. Comprobar separabilidad. |
| 4.6.2 | 64 | Derivadas | 7D | Parcial | [REG](#ref-reg) · [Verificado](#apartado-462) | Ampliar diferencias centrales a primera y segunda derivada, gaussianas y recurrencia de Hermite hasta orden seis. |
| 4.7 | 67 | Convolución con Imágenes Integrales | 7E | Pendiente | [Verificado](#apartado-47) | Comparar sumas rectangulares por cuatro accesos con suma directa, incluyendo los bordes. |
| 4.7.1 | 72 | Ejemplo | 7E | Pendiente | [Verificado](#apartado-471) | Rehacer la tabla de prefijos del ejemplo y contrastar la convolución de caja. |
| 4.8 | 73 | Respuesta de Sistemas lineales invariantes en el tiempo a exponenciales complejas | 7C | Pendiente | [Verificado](#apartado-48) | Verificar que una exponencial compleja conserva su frecuencia y medir ganancia y fase. |

## 5. Fourier y muestreo

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 5.1 | 75 | Representación de señales periódicas | 8B | Pendiente | [Verificado](#apartado-51) | Reconstruir un periodo por suma de armónicos y comprobar ortogonalidad. |
| 5.2 | 76 | Cálculo de la Transformada Discreta de Fourier | 8B | Con evidencia | [DFT](#ref-dft) · [Verificado](#apartado-52) | Comprobar la suma directa sobre un vector representado por una fila. |
| 5.2.1 | 78 | Implementación de la Transformada de Fourier | 8B | Con evidencia | [DFT](#ref-dft) · [Verificado](#apartado-521) | Revisar signo de las raíces y normalización de la inversa. |
| 5.2.2 | 80 | Ejemplo | 8B | Pendiente | [Verificado](#apartado-522) | Reproducir los coeficientes 7, −3i, −3 y 3i del vector de cuatro muestras. |
| 5.2.3 | 80 | Ejemplo | 8B | Pendiente | [Verificado](#apartado-523) | Descomponer y reconstruir el pulso periódico de nueve muestras. |
| 5.3 | 82 | Transformada Rápida de Fourier | 8B | Con evidencia | [DFT](#ref-dft) · [Verificado](#apartado-53) | Contrastar radix 2 con la suma directa para longitudes compatibles. |
| 5.3.1 | 84 | Ejemplo | 8B | Pendiente | [Verificado](#apartado-531) | Desglosar las mariposas del ejemplo de ocho muestras y contrastarlas con la DFT. |
| 5.3.2 | 85 | Complejidad | 8B | Pendiente | [Verificado](#apartado-532) | Contar operaciones al duplicar N y explicar N² frente a N log₂ N. |
| 5.3.3 | 85 | Implementación | 8B | Con evidencia | [DFT](#ref-dft) · [Verificado](#apartado-533) | Verificar caso base, combinación par e impar y validación de tamaños. |
| 5.4 | 88 | Transformada de Fourier de algunas funciones interesantes | 8B | Parcial | [DFT](#ref-dft) · [Verificado](#apartado-54) | Completar pares analíticos, incluyendo el efecto de observar un intervalo finito. |
| 5.4.1 | 88 | Exponencial Compleja | 8B | Pendiente | [Verificado](#apartado-541) | Situar el pico de una exponencial compleja en su índice entero. |
| 5.4.2 | 88 | Función seno | 8B | Pendiente | [Verificado](#apartado-542) | Verificar dos picos imaginarios opuestos para un seno alineado con la rejilla. |
| 5.4.3 | 89 | Función coseno | 8B | Pendiente | [Verificado](#apartado-543) | Verificar dos picos reales iguales para un coseno fuera de continua y Nyquist. |
| 5.4.4 | 89 | Función impulso unitario | 8B | Con evidencia | [DFT](#ref-dft) · [Verificado](#apartado-544) | Comprobar magnitud plana y fase de un impulso desplazado. |
| 5.4.5 | 90 | Constante | 8B | Con evidencia | [DFT](#ref-dft) · [Verificado](#apartado-545) | Una constante solo aporta continua con amplitud N por el valor de la muestra. |
| 5.4.6 | 90 | Escalón Unitario | 8B | Pendiente | [Verificado](#apartado-546) | Calcular la DFT del escalón truncado y tratar por separado la continua. |
| 5.4.7 | 91 | Caja | 8B | Pendiente | [Verificado](#apartado-547) | Comparar el pulso rectangular con la suma geométrica y localizar sus ceros. |
| 5.4.8 | 92 | Ejemplos | 8B | Pendiente | [Verificado](#apartado-548) | Reproducir las gráficas con fase y magnitud. Explicar la fuga espectral. |
| 5.5 | 95 | Propiedades de la Transformada Discreta de Fourier | 8B | Parcial | [DFT](#ref-dft) · [FF](#ref-ff) · [Verificado](#apartado-55) | Completar una prueba por propiedad indicando soporte, convención y factores de escala. |
| 5.5.1 | 95 | Periodicidad | 8B | Pendiente | [Verificado](#apartado-551) | Comparar el coeficiente k con k más N por suma directa. |
| 5.5.2 | 97 | Linealidad | 8B | Pendiente | [Verificado](#apartado-552) | Verificar la transformada de una combinación lineal compleja. |
| 5.5.3 | 97 | Desplazamiento en tiempo | 8B | Parcial | [DFT](#ref-dft) · [Verificado](#apartado-553) | Generalizar el impulso a un corrimiento circular arbitrario y comprobar su rampa de fase. |
| 5.5.4 | 98 | Desplazamiento en frecuencia | 8B | Pendiente | [Verificado](#apartado-554) | Modular por una exponencial y verificar la permutación circular del espectro. |
| 5.5.5 | 98 | Conjugación | 8B | Pendiente | [Verificado](#apartado-555) | Contrastar conjugación temporal con conjugación e inversión espectral. |
| 5.5.6 | 99 | Inversión en Tiempo | 8B | Pendiente | [Verificado](#apartado-556) | Verificar inversión circular de índices, incluido el origen. |
| 5.5.7 | 99 | Escalamiento en tiempo | 8B | Pendiente | [Verificado](#apartado-557) | Distinguir reindexado invertible módulo N de diezmado con solapamiento. |
| 5.5.8 | 100 | Convolución | 8B | Con evidencia | [FF](#ref-ff) · [ESP](#ref-esp) · [Verificado](#apartado-558) | Comparar convolución circular directa y producto espectral bajo borde periódico. |
| 5.5.9 | 101 | Multiplicación | 8B | Pendiente | [Verificado](#apartado-559) | Contrastar producto puntual con convolución circular espectral dividida por N. |
| 5.5.10 | 102 | Diferenciación en Tiempo | 8B | Pendiente | [Verificado](#apartado-5510) | Comparar la diferencia periódica con su multiplicador espectral exacto. |
| 5.5.11 | 103 | Diferenciación en Frecuencia | 8B | Pendiente | [Verificado](#apartado-5511) | Derivar el espectro continuo en frecuencia de una secuencia finita y contrastar con diferencias pequeñas. |
| 5.5.12 | 103 | Propiedades de Simetría de la transformada de Fourier | 8B | Parcial | [DFT](#ref-dft) · [Verificado](#apartado-5512) | Verificar simetría hermítica para datos reales y los índices autoconjugados. |
| 5.5.13 | 104 | Relación de Parseval | 8B | Con evidencia | [DFT](#ref-dft) · [Verificado](#apartado-5513) | Comprobar igualdad de energías al dividir la espectral por el número de muestras. |
| 5.5.14 | 105 | Resumen de Propiedades | 8B | Pendiente | [Verificado](#apartado-5514) | Vincular cada identidad a una prueba y anotar restricciones y normalización. |
| 5.6 | 106 | Transformada discreta de Fourier en Dos dimensiones | 8B | Con evidencia | [DFT](#ref-dft) · [Verificado](#apartado-56) | Verificar ejes y signo en una matriz rectangular, incluida su inversa. |
| 5.6.1 | 107 | Ejemplo | 8B | Parcial | [DFT](#ref-dft) · [Verificado](#apartado-561) | Reproducir la matriz del ejemplo por renglones y columnas y mostrar el paso intermedio. |
| 5.7 | 108 | Implementación de la Transformada Discreta de Fourier en 2D | 8B | Con evidencia | [DFT](#ref-dft) · [Verificado](#apartado-57) | Contrastar DFT y FFT separables con datos complejos y medir el error de reconstrucción. |
| 5.7.1 | 111 | Ejemplo | 8B | Pendiente | [Verificado](#apartado-571) | Predecir las dos coordenadas espectrales de un coseno bidimensional. |
| 5.7.2 | 111 | Ejemplo | 8B | Pendiente | [Verificado](#apartado-572) | Generar filas desplazadas con semilla fija y explicar la recta espectral diagonal. |
| 5.8 | 113 | Convolución utilizando TF | 8B | Con evidencia | [FF](#ref-ff) · [ESP](#ref-esp) · [Verificado](#apartado-58) | Comparar la suma espacial y el producto espectral con igual extensión e índices. |
| 5.9 | 114 | Teorema del Muestreo para señales discretas | 8C | Pendiente | [Verificado](#apartado-59) | Comparar espectros antes y después de diezmar con y sin prefiltro. |
| 5.9.1 | 115 | Teorema del muestreo de Nyquist | 8C | Pendiente | [Verificado](#apartado-591) | Ensayar por encima, en el límite y por debajo de dos veces la frecuencia máxima. Variar la fase. |
| 5.9.2 | 117 | Transformada Discreta de Fourier de un tren de Pulso | 8C | Pendiente | [Verificado](#apartado-592) | Predecir espaciado y escala de las líneas de un tren periódico de pulsos. |
| 5.10 | 119 | Teorema del Muestreo señales continuas | 8C | Pendiente | [Verificado](#apartado-510) | Justificar la separación de réplicas espectrales para una señal limitada en banda. |
| 5.10.1 | 120 | Transformada de Fourier de una señal periódica | 8C | Pendiente | [Verificado](#apartado-5101) | Relacionar coeficientes de serie con líneas espectrales y sus unidades. |
| 5.10.2 | 121 | Transformada de Fourier de un Tren de Pulsos | 8C | Pendiente | [Verificado](#apartado-5102) | Calcular el periodo recíproco del tren de impulsos y distinguirlo de la DFT finita. |
| 5.10.3 | 123 | Señal Muestreada en el Tiempo | 8C | Pendiente | [Verificado](#apartado-5103) | Mostrar cómo se superponen réplicas al aumentar el intervalo de muestreo. |
| 5.10.4 | 124 | Integración de la señal continua | 8C | Pendiente | [Verificado](#apartado-5104) | Interpolar mediante sinc truncada y verificar las muestras originales. |
| 5.10.5 | 125 | Ejemplos | 8C | Pendiente | [Verificado](#apartado-5105) | Medir error entre muestras al cambiar la frecuencia y el ancho de truncamiento. |

## 6. Coseno y wavelets

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 6.1 | 129 | Transformada Coseno a partir de la Transformada de Fourier | 8D | Pendiente | [Verificado](#apartado-61) | Derivar la transformada coseno por extensión par y contrastarla con la suma explícita. |
| 6.1.1 | 131 | Transformada Inversa | 8D | Pendiente | [Verificado](#apartado-611) | Deshacer la extensión y verificar amplitud y extremos del vector. |
| 6.1.2 | 132 | Ejemplo | 8D | Pendiente | [Verificado](#apartado-612) | Rehacer la comparación del ejemplo entre Fourier de la extensión y coseno del original. |
| 6.2 | 132 | Definición de la DCT | 8D | Pendiente | [Verificado](#apartado-62) | Construir las bases de cosenos con pesos y convención de normalización explícitos. |
| 6.2.1 | 134 | Transformada Coseno Inversa | 8D | Pendiente | [Verificado](#apartado-621) | Verificar la inversa para vectores constantes y no simétricos. |
| 6.2.2 | 136 | Transformadas Coseno Utilizadas | 8D | Pendiente | [Verificado](#apartado-622) | Comparar tipos I a IV y comprobar sus pares inversos y factores. |
| 6.2.3 | 136 | Ejemplo de aplicación | 8D | Pendiente | [Verificado](#apartado-623) | Filtrar la sinusoidal con ruido reproducible y medir el error antes y después. |
| 6.2.4 | 137 | Transformada Discreta Coseno en dos Dimensiones | 8D | Pendiente | [Verificado](#apartado-624) | Comparar suma 2D directa con dos pasadas 1D sobre una matriz rectangular. |
| 6.2.5 | 138 | Compresión de Imágenes utilizando TDC | 8D | Pendiente | [Verificado](#apartado-625) | Variar los coeficientes retenidos en bloques y medir error y proporción retenida. |
| 6.3 | 139 | Transformada Wavelet | 8E | Pendiente | [Verificado](#apartado-63) | Separar aproximación y detalle mediante filtros de análisis y submuestreo. |
| 6.3.1 | 141 | Ejemplo | 8E | Pendiente | [Verificado](#apartado-631) | Resolver las ocho muestras con semisuma y semidiferencia. Registrar la discrepancia final 10/16 entre texto y tabla. |
| 6.3.2 | 141 | Antitransformada Wavelet | 8E | Pendiente | [Verificado](#apartado-632) | Invertir cada nivel y reconstruir incluso un impulso en el extremo. |
| 6.3.3 | 142 | Transformada Wavelet para compresión de señales | 8E | Pendiente | [Verificado](#apartado-633) | Umbralizar detalles y medir error de reconstrucción frente a coeficientes retenidos. |
| 6.3.4 | 142 | Transformada Wavelet en dos dimensiones | 8E | Pendiente | [Verificado](#apartado-634) | Verificar las cuatro subbandas con franjas horizontales y verticales. |
| 6.3.5 | 146 | Ejemplo de compresión de Imágenes | 8E | Pendiente | [Verificado](#apartado-635) | Comparar máscaras y niveles sobre Lena local y una matriz de referencia sintética. |

## 7. Filtros

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 7.1 | 149 | Filtros Pasa bajas | 9B | Con evidencia | [FF](#ref-ff) · [ESP](#ref-esp) · [Verificado](#apartado-71) | Preservar una constante bajo borde periódico y medir atenuación sobre un tono. |
| 7.2 | 151 | Filtros Pasa Altas | 9B | Con evidencia | [FF](#ref-ff) · [ESP](#ref-esp) · [Verificado](#apartado-72) | Anular la continua y reconstruir la entrada al sumar las bandas sin cuantizar. |
| 7.3 | 152 | Filtro pasa bajas Butterworth | 9B | Con evidencia | [FF](#ref-ff) · [Verificado](#apartado-73) | Comprobar ganancia 0,5 en el corte con la convención del laboratorio y variar el orden. |
| 7.4 | 153 | Filtros de pasa banda | 9B | Pendiente | [Verificado](#apartado-74) | Aislar el tono central de una mezcla de tres tonos. |
| 7.4.1 | 154 | Ejemplo | 9B | Pendiente | [Verificado](#apartado-741) | Desplazar una gaussiana y contrastar frecuencia central y ancho de banda. |
| 7.5 | 155 | Filtro de Gabor | 9B | Pendiente | [Verificado](#apartado-75) | Construir las partes real e imaginaria de una gaussiana modulada y verificar sintonía. |
| 7.5.1 | 156 | Filtro de Gabor en dos dimensiones | 9B | Pendiente | [Verificado](#apartado-751) | Distinguir orientaciones de franjas y comparar cálculo directo con separable. |
| 7.6 | 159 | Filtro de Wiener | 9C | Pendiente | [Verificado](#apartado-76) | Restaurar una degradación conocida con ruido fijo. Proteger ceros del denominador y medir error. |
| 7.7 | 162 | Cómo entonar un filtro | 9B | Pendiente | [Verificado](#apartado-77) | Convertir Hz a índices de DFT y ciclos por píxel a índices por eje. |
| 7.7.1 | 162 | Ejemplo | 9B | Pendiente | [Verificado](#apartado-771) | Recuperar el tono de 100 Hz y mostrar cómo cambia su índice al variar el muestreo. |
| 7.8 | 163 | Filtro Elimina Banda | 9B | Pendiente | [Verificado](#apartado-78) | Suprimir la interferencia elegida y conservar una frecuencia de control. |
| 7.9 | 164 | Filtro de Mediana | 9D | Pendiente | [Verificado](#apartado-79) | Inyectar sal y pimienta con semilla fija y comparar mediana manual y media. |
| 7.10 | 166 | Filtro Binario | 9D | Pendiente | [Verificado](#apartado-710) | Validar dilatación, erosión, apertura y cierre sobre máscaras binarias con borde explícito. |
| 7.11 | 167 | Filtro de Membrana | 9E | Pendiente | [Verificado](#apartado-711) | Plantear fidelidad y suavidad. Comparar energía inicial y final a distintos pesos. |
| 7.11.1 | 167 | Probabilidad de un evento | 9E | Pendiente | [Verificado](#apartado-7111) | Calcular frecuencias relativas y verificar normalización. |
| 7.11.2 | 168 | Probabilidad condicional | 9E | Pendiente | [Verificado](#apartado-7112) | Verificar una tabla condicional y tratar el condicionante de probabilidad cero. |
| 7.11.3 | 169 | Independencia | 9E | Pendiente | [Verificado](#apartado-7113) | Comprobar factorización conjunta en casos independientes y dependientes. |
| 7.11.4 | 169 | Regla de Bayes | 9E | Pendiente | [Verificado](#apartado-7114) | Reconstruir una posterior con priori y verosimilitud y comprobar la suma. |
| 7.11.5 | 169 | Estimador de máxima verosimilitud | 9E | Pendiente | [Verificado](#apartado-7115) | Comparar el máximo de una verosimilitud gaussiana con la media muestral. Distinguir ML y MAP. |
| 7.11.6 | 171 | Interpretación del filtro de Membrana en el dominio de la Frecuencia | 9E | Pendiente | [Verificado](#apartado-7116) | Con borde periódico, comparar la solución espectral y el residuo de la ecuación espacial. |

## 8. Registro

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 8.1 | 175 | Registro | 10B | Con evidencia | [REG](#ref-reg) · [Verificado](#apartado-81) | Estimar una transformación afín conocida con Gauss–Newton y Levenberg–Marquardt. Medir error y falta de textura. |

## 9. Calibración

| Apartado | Pág. | Tema | Etapa | Estado inicial | Evidencia | Control de cierre |
| --- | ---: | --- | --- | --- | --- | --- |
| 9.1 | 181 | El modelo de cámara pinhole | 11B | Parcial | [DEP](#ref-dep) · [Verificado, 11B](#apartado-91) · [Visor](#visor-11b) | Derivar la proyección 3D a 2D y conectarla con la profundidad por disparidad. Tratar Z nula. |
| 9.2 | 183 | Cámaras CCD | 11B | Pendiente | [Verificado, 11B](#apartado-92) · [Visor](#visor-11b) | Explicar la discretización del sensor CCD y convertir tamaño físico a coordenadas de píxel. |
| 9.3 | 183 | Propiedades de la cámara Proyectiva | 11B | Pendiente | [Verificado, 11B](#apartado-93) · [Visor](#visor-11b) | Verificar invariancia ante escala homogénea no nula y tratar puntos en el infinito. |
| 9.4 | 184 | Calibración de Cámaras a partir de puntos correspondientes | 11B | Pendiente | [Verificado, 11B](#apartado-94) · [Visor](#visor-11b) | Estimar la cámara desde correspondencias conocidas y evaluar puntos reservados. |
| 9.4.1 | 184 | Centro de la Cámara | 11B | Pendiente | [Verificado, 11B](#apartado-941) · [Visor](#visor-11b) | Recuperar el centro homogéneo de cámara y comprobar que su proyección es el vector nulo. |
| 9.4.2 | 184 | Descomposición RQ | 11B | Pendiente | [Verificado, 11B](#apartado-942) · [Visor](#visor-11b) | Implementar RQ por rotaciones y comprobar triangularidad, ortogonalidad y signos. |
| 9.4.3 | 185 | Ejemplo | 11B | Pendiente | [Verificado, 11B](#apartado-943) · [Visor](#visor-11b) | Reproducir la matriz de la página 185 y acotar el residuo del producto RQ. |
| 9.4.4 | 186 | Cálculo del modelo utilizando puntos 3D - 2D | 11B | Pendiente | [Verificado, 11B](#apartado-944) · [Visor](#visor-11b) | Construir el sistema 3D–2D normalizado y detectar rango insuficiente y configuraciones degeneradas. |
| 9.4.5 | 187 | Ejemplo | 11B | Pendiente | [Verificado, 11B](#apartado-945) · [Visor](#visor-11b) | Reproyectar las correspondencias del ejemplo y medir el error en píxeles tras deshomogeneizar. |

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

## Seguimiento 7B

[PR #20](https://github.com/marting07/image-processing/pull/20) · [Revisión probada 48c15b9](https://github.com/marting07/image-processing/commit/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08) · [Laboratorio y comandos](laboratorio-7b.md#repetir-las-comprobaciones) · [Prácticas](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/lab/signal_study.py) · [Gráficas](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/app/signal_plot.py) · [Recorrido con Ondas RGB](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/validation/reference.py#L219)

Los resultados observados coinciden con las predicciones enlazadas en
cada experimento. Se exigió igualdad exacta para índices, conteos y
ejemplos binarios pequeños, error absoluto ≤ 10⁻¹² en trigonometría y
≤ 10⁻⁹ en las expansiones decimales de sistemas. Pasaron las 40 pruebas
de 7B y las 361 del laboratorio a 1× y 2×. Los estados de partida permanecen
en la tabla. La columna de evidencia indica el estado actual.

Cada prueba se puede ejecutar por separado con el comando de su guía.
Las demostraciones especifican el dominio de validez de los resultados.

<a id="apartado-21"></a>

### 2.1 · Dominio y muestreo

Pendiente → **Verificado**. Para 4t V con Δt = 0.25 s e índices −2…2 se obtuvieron (−2, −1, 0, 1, 2) V. En el perfil espacial se cotejaron ambos ejes y canales sin modificar la imagen.

[sample](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L13) · [test_sampling_units](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals.py#L14) · [profile](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/profile.py#L7) · [test_profile_axes_and_channels](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signal_study.py#L12) · [test_inspector_channel_row_and_column](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals_window.py#L32) · [Derivación y experimento](senales.md#s21)

<a id="apartado-22"></a>

### 2.2 · Señales básicas

Pendiente → **Verificado**. En (−0.25, 0, 0.25) s se obtuvieron (0, 1, 0), (−j, 1, j), (2, 2, 0) y (0, 1, 1). En el visor las cuatro funciones comparten el eje temporal y el de muestras para un mismo paso.

[sample](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L13) · [test_common_axis](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals.py#L17) · [test_common_axes_and_sample_mass](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signal_study.py#L39) · [Derivación y experimento](senales.md#s22)

<a id="apartado-221"></a>

### 2.2.1 · Sinusoide

Pendiente → **Verificado**. A = 3, f = 2 Hz y φ = −π/2 dieron 3, −3 y 3 en 1/8, 3/8 y 5/8 s. El periodo es 1/2 s.

[sinusoid](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L21) · [test_phase_and_amplitude](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals.py#L28) · [Derivación y experimento](senales.md#s221)

<a id="apartado-222"></a>

### 2.2.2 · Exponencial compleja

Pendiente → **Verificado**. Con ω = 1 rad/s se verificaron las componentes de 1, j, −1 y −j, todas de módulo uno.

[exponential](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L27) · [test_euler](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals.py#L32) · [Derivación y experimento](senales.md#s222)

<a id="apartado-223"></a>

### 2.2.3 · Impulso unitario

Parcial → **Verificado**. Para anchos 1, 1/2 y 1/4 s los pulsos rectangulares tuvieron área 1. La delta discreta desplazada dos índices sumó 1. Se explica la diferencia respecto de la distribución de Dirac.

[pulse](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L34) · [delta](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L42) · [test_unit_mass](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals.py#L39) · [Derivación y experimento](senales.md#s223)

<a id="apartado-224"></a>

### 2.2.4 · Escalón unitario

Pendiente → **Verificado**. Se fijó u(0) = 1. La primera diferencia coincidió con la delta discreta en los once índices de −5 a 5.

[step](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L49) · [delta](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L42) · [test_step_difference](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals.py#L48) · [Derivación y experimento](senales.md#s224)

<a id="apartado-23"></a>

### 2.3 · Periodicidad

Pendiente → **Verificado**. Para −2 Hz se confirmó el periodo fundamental 0.5 s y el cambio de signo en 0.25 s. El escalón refutó diez desplazamientos y la derivación descarta todo periodo positivo.

[exponential](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L27) · [step](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L49) · [test_period_and_counterexample](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals.py#L53) · [Derivación y experimento](senales.md#s23)

<a id="apartado-231"></a>

### 2.3.1 · Combinaciones de señales

Pendiente → **Verificado**. Los cuatro incisos dieron 2/25, 2π, π/2 y 1/2 s. Para tonos de 1 y √2 Hz se justificó la ausencia de periodo común.

[harmonic_period](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L55) · [sinusoid](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L21) · [test_continuous_examples](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals.py#L61) · [Derivación y experimento](senales.md#s231)

<a id="apartado-232"></a>

### 2.3.2 · Coseno muestreado

Pendiente → **Verificado**. Con pasos 0.1, 0.2 y 0.3 s se verificaron 100, 50 y 100 muestras por periodo. Se descartaron todos los periodos positivos menores. El tercer caso vuelve al máximo tras tres vueltas, corrigiendo la conclusión de la página 36.

[discrete_period](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L66) · [test_discrete_examples](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals.py#L78) · [test_wave_controls_and_period](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals_window.py#L81) · [Derivación y experimento](senales.md#s232)

<a id="apartado-24"></a>

### 2.4 · Simetría y reconstrucción

Pendiente → **Verificado**. Las partes par e impar recuperaron exactamente (1, 2, 3, 6, 8). También se comprobó el último píxel en una fila de ancho par y el perfil de un único punto.

[parity](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L75) · [test_parity_reconstruction](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals.py#L93) · [test_even_width_parity_and_last_pixel](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals_window.py#L53) · [Derivación y experimento](senales.md#s24)

<a id="apartado-241"></a>

### 2.4.1 · Cancelación y energía

Pendiente → **Verificado**. La parte impar se anuló en cero. Tanto su suma como la suma del producto par por impar dieron cero. Se obtuvo 114 = 81.5 + 32.5 para la energía.

[parity](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/signals.py#L75) · [test_odd_product_and_energy](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals.py#L101) · [Derivación y experimento](senales.md#s241)

<a id="apartado-31"></a>

### 3.1 · Entrada y operador

Pendiente → **Verificado**. Con reposo inicial, la acumulación seguida de diferencia recuperó (2, 5, 1). En paralelo, doble entrada más diferencia produjo (6, 13, −2).

[accumulate](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L67) · [difference](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L61) · [gain](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L44) · [test_connections](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_systems.py#L23) · [Derivación y experimento](sistemas.md#s31)

<a id="apartado-311"></a>

### 3.1.1 · Inversión

Pendiente → **Verificado**. Las ganancias −2 y −1/2 recuperaron la entrada. Los valores 260 y 300 produjeron ambos 255 al saturar.

[gain](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L44) · [clip](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L54) · [test_inverse](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_systems.py#L29) · [Derivación y experimento](sistemas.md#s311)

<a id="apartado-312"></a>

### 3.1.2 · Causalidad

Pendiente → **Verificado**. Cuatro sistemas causales conservaron el prefijo común. El anticipo dio 1 frente a 9 en n = 1 para entradas con el mismo pasado y presente.

[shift](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L24) · [test_causality](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_systems.py#L35) · [test_systems_and_causality](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_signals_window.py#L101) · [Derivación y experimento](sistemas.md#s312)

<a id="apartado-313"></a>

### 3.1.3 · Estabilidad

Pendiente → **Verificado**. La diferencia alcanzó la cota 2M = 6. El acumulador de unos terminó en 1, 8 y 64 al aumentar la longitud. Se comprobó la sucesión con semillas 1 y 2 y la cota de la suma de inversos de cuadrados.

[difference](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L61) · [accumulate](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L67) · [test_bounds](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_systems.py#L42) · [Derivación y experimento](sistemas.md#s313)

<a id="apartado-32"></a>

### 3.2 · Desplazamiento y bordes

Pendiente → **Verificado**. Las rutas con seno coincidieron para cinco desplazamientos. Con umbral inclusivo en cero, el primer valor fue 1 frente a 0 según el orden del relleno.

[shift_paths](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L32) · [shift](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L24) · [test_shift](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_systems.py#L56) · [Derivación y experimento](sistemas.md#s32)

<a id="apartado-321"></a>

### 3.2.1 · Superposición

Pendiente → **Verificado**. La diferencia de 2x − z y la combinación de diferencias dieron (1, 10, −9). El umbral aplicado a la suma dio 1 frente a 0 al sumar las salidas.

[difference](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L61) · [threshold](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L49) · [test_superposition](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_systems.py#L68) · [Derivación y experimento](sistemas.md#s321)

<a id="apartado-33"></a>

### 3.3 · Clasificación de sistemas

Pendiente → **Verificado**. Los cuatro casos respetaron superposición con reposo inicial. Diferencia, suma móvil y recurrencia conmutaron con el retardo unitario. La matriz de repetición falló. La guía justifica también causalidad y cotas.

[shift_paths](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L32) · [test_four_cases](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_systems.py#L84) · [Derivación y experimento](sistemas.md#s33)

<a id="apartado-331"></a>

### 3.3.1 · Primera diferencia

Pendiente → **Verificado**. Con retardo unitario se obtuvo (0, 2, 3) por ambas rutas. Con anticipo, el recorte intermedio dio (5, −4, −1) frente a (3, −4, 0).

[difference](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L61) · [shift_paths](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L32) · [test_difference](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_systems.py#L93) · [Derivación y experimento](sistemas.md#s331)

<a id="apartado-332"></a>

### 3.3.2 · Límite inferior de la suma

Pendiente → **Verificado**. La suma móvil de dos muestras y el prefijo desde cero conmutaron con el retardo. Al fijar el inicio en 1 se obtuvieron (0, 2, 7) y (0, 0, 5).

[moving_sum](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L81) · [accumulate](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L67) · [test_lower_limit](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_systems.py#L99) · [Derivación y experimento](sistemas.md#s332)

<a id="apartado-333"></a>

### 3.3.3 · Recurrencia y serie

Pendiente → **Verificado**. La recurrencia y la expansión coincidieron para tres estados iniciales. Con reposo, δ[n−1] dio (0, 1, 1/4, 1/16), mientras δ[n] dio (1, 1/4, 1/16, 1/64). Se distinguen el enunciado y la tabla de los apuntes.

[recurrence](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L96) · [geometric_sum](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L106) · [test_recurrence](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_systems.py#L109) · [Derivación y experimento](sistemas.md#s333)

<a id="apartado-334"></a>

### 3.3.4 · Conmutación matricial

Pendiente → **Verificado**. Se contrastó AD = DA con los tres vectores de la base en cuatro matrices y siete desplazamientos. La matriz de diferencia conmuta con el retardo unitario. La de filas idénticas produce (0, 0, 0) frente a (0, 2, 2).

[apply_matrix](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L126) · [commutes](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/image_processing/operations/systems.py#L140) · [test_commutation](https://github.com/marting07/image-processing/blob/48c15b9cbf7c0d8e14ad085b596d7038bc1d7a08/tests/test_systems.py#L120) · [Derivación y experimento](sistemas.md#s334)

**Pendientes y límites.** Se comprobaron los 22 criterios de 7B.
El visor muestra tramos finitos y la paridad usa centro entero. La
inspección 1D conserva la cadena sin promover resultados a imágenes.
Quedan para 7C las sumas de correlación y convolución y sus convenciones
de soporte. El muestreo de 7B no acredita la reconstrucción de 8C.

## Seguimiento 7C

[PR #21](https://github.com/marting07/image-processing/pull/21) · [Revisión probada 045cc40](https://github.com/marting07/image-processing/commit/045cc40d443a169693d58fcf495f3ac06f9490ad) · [Práctica y comandos](laboratorio-7c.md#repetir-las-comprobaciones) · [Visor 1D](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/app/sequence_dialog.py) · [Recorrido con Ondas RGB](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/validation/reference.py#L251)

Los doce resultados coincidieron con las predicciones de los experimentos
enlazados. Las comparaciones de productos enteros y ejemplos representables
en binario son exactas. Para las exponenciales se admite error absoluto
de hasta 10⁻¹² en las pruebas indicadas. Pasaron las 28 pruebas de 7C y
las 389 del laboratorio a escalas 1× y 2×. La columna de evidencia recoge
el estado actual y la tabla conserva las clasificaciones iniciales.

<a id="apartado-41"></a>

### 4.1 · Correlación

Parcial → **Verificado**. Al conjugar la plantilla (2j, 1) y recorrer los rezagos −1, 0 y 1 sobre (1+2j, 3−j), se obtuvo (1+2j, 7−3j, −2−6j). Se comprobó también el relleno en el primer rezago.

[correlate](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/sequence_filter.py#L92) · [terms](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/sequence_filter.py#L71) · [indices](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/sequence_filter.py#L42) · [test_complex_correlation](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_sequence_filter.py#L9) · [test_negative_lags_and_support](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_sequence_window.py#L35) · [Derivación y experimento](sumas-1d.md#s41)

<a id="apartado-411"></a>

### 4.1.1 · Propiedades de la correlación

Pendiente → **Verificado**. Intercambiar las señales invirtió los rezagos y conjugó la salida. Retrasar dos posiciones la señal, la plantilla o ambas llevó el máximo de 1 a 3, −1 y 1 respectivamente. También se comprobó la conjugación de los coeficientes de la plantilla.

[correlate](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/sequence_filter.py#L92) · [test_correlation_symmetry](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_sequence_filter.py#L18) · [test_correlation_shifts](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_sequence_filter.py#L26) · [test_correlation_linearity](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_sequence_filter.py#L39) · [Derivación y experimento](sumas-1d.md#s411)

<a id="apartado-412"></a>

### 4.1.2 · Máximos de una plantilla repetida

Pendiente → **Verificado**. Las cinco repeticiones de (0, 1, 2, 3, 4) dieron máximos de 30 en 0, 5, 10, 15 y 20. Añadir una copia de amplitud doble dio un único máximo de 60 en 25.

[maxima](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/sequence_filter.py#L102) · [correlate](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/sequence_filter.py#L92) · [test_ramp_repetitions](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_sequence_filter.py#L47) · [test_tied_peaks_and_impulse_orientation](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_sequence_window.py#L66) · [Derivación y experimento](sumas-1d.md#s412)

<a id="apartado-413"></a>

### 4.1.3 · Orientación en dos dimensiones

Con evidencia → **Verificado**. Con impulso central de 180, plantilla asimétrica y divisor 45, la posición [1, 1] dio 1620/45 = 36 en correlación y 180/45 = 4 en convolución. Se verificaron los dos bloques centrales de 3 × 3.

[pixel_terms](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/convolution.py#L73) · [apply_kernel](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/convolution.py#L98) · [test_template_lags](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_plane_sums.py#L13) · [Derivación y experimento](sumas-2d.md#s413)

<a id="apartado-42"></a>

### 4.2 · Suma ponderada de impulsos

Parcial → **Verificado**. La suma explícita recuperó las tres secuencias de prueba con error cero, incluida (2j, 1, −4j, 0, 7). Se contrastó con el impulso identidad.

[reconstruct](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/sequence_filter.py#L120) · [convolve](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/sequence_filter.py#L97) · [test_impulse_reconstruction](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_sequence_filter.py#L59) · [delta](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/signals.py#L42) · [Derivación y experimento](sumas-1d.md#s42)

<a id="apartado-43"></a>

### 4.3 · Convolución y contraste entre dimensiones

Parcial → **Verificado**. Para (1, 2, 3) y (2, −1) se obtuvieron (2, 3, 4, −3), (2, 3, 4) y (−1, 3, 4) en soporte completo, recorte y extensión periódica. Con la plantilla de tres pesos centrada, ambas filas 2D coincidieron con la parte interior del soporte completo antes de saturar. La primera dio (400, 220, −190, −10) en convolución.

[convolve](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/sequence_filter.py#L97) · [terms](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/sequence_filter.py#L71) · [test_support_and_products](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_sequence_filter.py#L64) · [pixel_terms](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/convolution.py#L73) · [test_full_rows_and_centered_plane](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_plane_sums.py#L27) · [Experimento 2D](sumas-2d.md#s43plano) · [Derivación y experimento](sumas-1d.md#s43)

<a id="apartado-431"></a>

### 4.3.1 · Propiedades de la convolución

Parcial → **Verificado**. Se comprobaron conmutatividad, asociatividad, distributividad y traslación de dos muestras en soporte completo. Ambas agrupaciones dieron (400, −204, −192, −1, −3). El recorte con longitudes distintas rompe la igualdad de forma.

[convolve](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/sequence_filter.py#L97) · [test_convolution_properties](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_sequence_filter.py#L81) · [Derivación y experimento](sumas-1d.md#s431)

<a id="apartado-432"></a>

### 4.3.2 · Suma geométrica

Pendiente → **Verificado**. La suma directa y la fórmula cerrada dieron S₄(1) = 5 y S₃(0.5) = 1.875. Para razón 1 + 10⁻¹⁰ e índice final 20 se verificó la tolerancia de 10⁻¹².

[geometric_sums](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/exponential_response.py#L45) · [test_geometric_sums](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_exponential_response.py#L13) · [Derivación y experimento](exponenciales.md#s432)

<a id="apartado-433"></a>

### 4.3.3 · Exponenciales causales y otros ejemplos

Pendiente → **Verificado**. Las primeras cuatro muestras fueron (1, 0.75, 0.4375, 0.234375) para bases 0.5 y 0.25, y (1, 1, 0.75, 0.5) para dos bases de 0.5. La ventana fija de tres términos dio 0.4375 y 0.0712890625 en n = 2 para convolución y correlación. El impulso recuperó (1, 3, −2) y las dos rutas de diferencia dieron (2, 3, −12, 9, −2).

[causal_response](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/exponential_response.py#L57) · [test_causal_bases](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_exponential_response.py#L24) · [test_fixed_window](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_exponential_response.py#L37) · [test_impulse_and_difference](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_exponential_response.py#L48) · [convolve](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/sequence_filter.py#L97) · [Derivación y experimento](exponenciales.md#s433)

<a id="apartado-44"></a>

### 4.4 · Nueve productos en el plano

Con evidencia → **Verificado**. El inspector y la suma manual dieron subtotales −14, 23 y −14. La suma −5 con divisor 2 y desplazamiento 128 produjo 125.5 antes del redondeo y 126 al final.

[pixel_terms](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/convolution.py#L73) · [apply_kernel](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/convolution.py#L98) · [test_nine_signed_products](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_plane_sums.py#L49) · [Inspector 2D](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/app/kernel_detail.py) · [test_signed_subtotals_in_plane_inspector](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_sequence_window.py#L143) · [Derivación y experimento](sumas-2d.md#s44)

<a id="apartado-45"></a>

### 4.5 · Núcleos separables

Con evidencia → **Verificado**. Las dos pasadas y el recorrido directo coincidieron en los seis píxeles de las seis configuraciones. Con ceros, réplica y reflexión, la esquina dio 13, 23 y 37 para la media y 13, 20 y 30 para el binomial.

[apply_kernel](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/convolution.py#L98) · [test_separable_corner_sums](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_plane_sums.py#L58) · [horizontal_sums](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/neighborhood.py#L75) · [filter_image](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/neighborhood.py#L95) · [Derivación y experimento](sumas-2d.md#s45)

<a id="apartado-48"></a>

### 4.8 · Respuesta a exponenciales complejas

Pendiente → **Verificado**. Con la media de dos muestras y m = 2 en N = 8 se mantuvo la frecuencia. Se obtuvo H = (1−j)/2, ganancia 0.707107, fase −π/4 y residuo de 2.22 × 10⁻¹⁶. Para m = 4 la fase quedó indefinida. La superposición de dos tonos coincidió con la predicción.

[periodic_response](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/exponential_response.py#L74) · [test_gain_and_phase](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_exponential_response.py#L56) · [convolve](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/image_processing/operations/sequence_filter.py#L97) · [test_null_response](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_exponential_response.py#L66) · [test_superposition](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_exponential_response.py#L74) · [test_causal_and_periodic_response](https://github.com/marting07/image-processing/blob/045cc40d443a169693d58fcf495f3ac06f9490ad/tests/test_sequence_window.py#L107) · [Derivación y experimento](exponenciales.md#s48)

**Pendientes y límites.** No quedan controles abiertos de 7C. Las sumas
1D admiten valores complejos y el visor de productos usa pesos reales.
El recorrido 2D mantiene el tamaño de imagen y cuantiza al final.
El inspector actualizado conserva la entrada de 7B y el resultado del
experimento. La identidad de diferencias en 4.3.3 no acredita el estudio
de derivadas de 4.6. Los apartados 4.6 y 4.7 permanecen en 7D y 7E.

## Seguimiento 7D

[PR #22](https://github.com/marting07/image-processing/pull/22) · [Revisión probada 67270e6](https://github.com/marting07/image-processing/commit/67270e60f98fb422a52be027fd2feb64541e2409) · [Controles reproducibles](laboratorio-7d.md#controles-reproducibles) · [spatial_derivatives](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/validation/reference.py#L283) · [Visor 7D](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/image_processing/app/spatial.py) · [Inspector de núcleos](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/image_processing/app/spatial_detail.py)

Los tres apartados superaron sus controles. Se preservan los estados
iniciales y los recuentos de partida. La evidencia nueva corresponde
a las 27 pruebas de 7D y al recorrido con Ondas RGB. Las 416 pruebas
pasaron a escalas 1× y 2×. Los resultados numéricos siguientes usan
tolerancia absoluta de 10⁻⁹ antes del redondeo salvo indicación distinta.

<a id="apartado-46"></a>

### 4.6 · Clasificación por respuesta

Parcial → **Verificado**. La suma de pesos esperada y observada fue 1 para los
tres suavizadores y 0 para las diferencias centrales. En la rampa
20 + 2x + y se conservaron los 116 niveles del centro. El gradiente
(2, 1) dio magnitud √5 y orientación 26.56505° a cinco decimales.
La curvatura fue nula dentro de la tolerancia.

[difference_kernel](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/image_processing/operations/spatial_kernels.py#L39) · [analyze](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/image_processing/operations/spatial_derivatives.py#L49) · [study](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/image_processing/lab/spatial_study.py#L67) · [test_ramp_and_orientation](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_derivatives.py#L52) · [test_smoothers](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_kernels.py#L18) · [test_ramp_separates_numeric_planes_from_shared_display_scale](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_study.py#L17) · [test_maps_reuse_planes_and_share_pixel](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_window.py#L36) · [Derivación y experimento](laboratorio-7d.md#clasificar-los-núcleos)

<a id="apartado-461"></a>

### 4.6.1 · Caja, binomial y gaussiana

Parcial → **Verificado**. Los tres suavizadores fueron simétricos y de suma
unitaria a 10⁻¹² para radios de 1 a 8. La prueba sobre una matriz de
2 × 4 con radio 3 y σ = 1.2 confirmó que la suma separable reproduce
la convolución directa en los ocho píxeles con ceros, réplica y reflexión.
El suavizado de 85.5 y 86.5 produjo 86 y 87 al cuantizar. Solo se
admite promover un suavizado completo de la entrada activa.

[smooth_kernel](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/image_processing/operations/spatial_kernels.py#L81) · [_convolve](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/image_processing/operations/spatial_derivatives.py#L15) · [test_smoothers](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_kernels.py#L18) · [test_separable_matches_direct](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_derivatives.py#L32) · [test_rgb_average_and_half_up_smoothing](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_study.py#L56) · [test_only_full_smoothing_can_be_promoted](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_window.py#L72) · [test_crop_cannot_be_promoted](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_window.py#L88) · [Derivación](nucleos-7d.md#comprobación-reproducible) · [Experimento](derivadas-7d.md#experimentos-reproducibles)

<a id="apartado-462"></a>

### 4.6.2 · Diferencias, derivadas gaussianas y Hermite

Parcial → **Verificado**. En el escalón 40 → 200, Dx central dio
80 y el laplaciano cambió de +160 a −160. Para 100 + x² + 2xy + 3y²
en el origen, las tres rutas dieron (Dxx, Dxy, Dyy) = (2, 2, 6) y
laplaciano 8, sin dirección definida. Sobre un impulso de amplitud
80, el laplaciano central de −320 se redujo a −26.178574 con el
laplaciano de gaussiana de radio 3 y σ = 1, a seis decimales.
La recurrencia en 2 reprodujo exactamente 1, 2, 3, 2, −5, −18, −11
desde orden 0 a 6. Se comprobó la cuarta diferencia con +1 final
mediante convolución repetida.

[repeated_difference](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/image_processing/operations/spatial_kernels.py#L33) · [hermite](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/image_processing/operations/spatial_kernels.py#L49) · [gaussian_derivative](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/image_processing/operations/spatial_kernels.py#L98) · [analyze](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/image_processing/operations/spatial_derivatives.py#L49) · [test_repetition_is_backward_difference](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_kernels.py#L32) · [test_hermite_and_analytic_scale](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_kernels.py#L49) · [test_moments_on_interior_polynomials](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_kernels.py#L61) · [test_polynomial_hessian](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_derivatives.py#L65) · [test_impulse_noise_and_log](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_derivatives.py#L84) · [test_step_preserves_sign_and_marks_undefined_angles](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_study.py#L35) · [test_scene_change_discards_and_cannot_chain](https://github.com/marting07/image-processing/blob/67270e60f98fb422a52be027fd2feb64541e2409/tests/test_spatial_window.py#L50) · [Derivación](nucleos-7d.md#hermite-y-muestreo) · [Experimento](laboratorio-7d.md#controles-reproducibles)

**Pendientes y límites.** No quedan criterios abiertos de 4.6. Los
órdenes 3 a 6 se inspeccionan en una dimensión sin ajuste de momentos.
Los mapas se limitan a las primeras y segundas derivadas. Las imágenes
integrales y el ejemplo de 4.7.1 siguen pendientes para 7E. Estudiar el
gradiente no cierra los controles de registro de 10B ni de flujo óptico.

## Seguimiento 7E

[PR #23](https://github.com/marting07/image-processing/pull/23) · [Revisión probada a397706](https://github.com/marting07/image-processing/commit/a397706e802c50236d3563dab70f85dca817cc55) · [Comandos y alcance](laboratorio-7e.md#repetir-las-comprobaciones) · [integral_regions](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/validation/reference.py#L314) · [Visor de regiones](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/image_processing/app/integral.py) · [Lienzos](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/image_processing/app/integral_canvas.py)

Se conserva la clasificación de partida. Se compararon enteros por
igualdad exacta antes de escalar las vistas. Las 23 pruebas de 7E y las
439 del laboratorio pasaron a escalas 1× y 2×. El recorrido con Ondas RGB
comprobó ambos apartados de forma independiente.

<a id="apartado-47"></a>

### 4.7 · Prefijos y suma de rectángulos

Pendiente → **Verificado**. La suma A − B − C + D coincidió con el recorrido
directo en los 137 rectángulos de cinco vistas y en 360 cajas, incluidas
las cuatro esquinas y ventanas que exceden la imagen. En la matriz
de filas (1, 2, 3) y (4, 5, 6), la consulta de (1, 1) a (2, 1) produjo
21 − 6 − 5 + 1 = 11, área 2 y media 5.5. La selección de 119 × 102
sobre Ondas RGB coincidió con la suma independiente de sus 12 138
muestras grises y reutilizó la tabla.

[integral_image](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/image_processing/operations/integral.py#L42) · [rectangle_terms](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/image_processing/operations/integral.py#L69) · [rectangle_sum](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/image_processing/operations/integral.py#L77) · [direct_sum](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/image_processing/operations/integral.py#L83) · [box_sums](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/image_processing/operations/integral.py#L111) · [inspect_region](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/image_processing/lab/integral_study.py#L88) · [test_all_rectangles](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/tests/test_integral.py#L42) · [test_boxes_against_direct](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/tests/test_integral.py#L58) · [test_exact_sums](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/tests/test_integral.py#L73) · [test_inclusive_inspection_uses_unscaled_values](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/tests/test_integral_study.py#L43) · [test_two_corners_and_single_pixel_reuse_table](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/tests/test_integral_window.py#L36) · [test_contribution_covers_only_its_prefix](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/tests/test_integral_canvas.py#L90) · [Derivación](prefijos-7e.md#derivacion) · [Experimento](laboratorio-7e.md#cuatro-lecturas)

<a id="apartado-471"></a>

### 4.7.1 · Ejemplo de las páginas 72 y 73

Pendiente → **Verificado**. Se reprodujeron los 35 prefijos y las 35
sumas de la caja de 3 × 3 sobre cinco filas de siete unos. El prefijo
final fue 35. En (3, 2) se obtuvo 20 − 5 − 8 + 2 = 9, en (3, 0)
se obtuvo 10 − 0 − 4 + 0 = 6 y en (0, 0) se obtuvo 4 − 0 − 0 + 0 = 4.
La media con área válida fue 1 en todas las posiciones.

[study](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/image_processing/lab/integral_study.py#L47) · [clipped_box](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/image_processing/operations/integral.py#L99) · [box_sums](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/image_processing/operations/integral.py#L111) · [test_example_471](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/tests/test_integral.py#L14) · [test_example_matches_all_prefixes_and_clipped_boxes](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/tests/test_integral_study.py#L13) · [test_example_center_corner_and_highlight](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/tests/test_integral_window.py#L58) · [test_prefix_marks_only_real_readings_with_their_sign](https://github.com/marting07/image-processing/blob/a397706e802c50236d3563dab70f85dca817cc55/tests/test_integral_canvas.py#L49) · [Tablas y derivación](prefijos-7e.md#ejemplo) · [Experimento](laboratorio-7e.md#ejemplo-de-calderón)

**Pendientes y límites.** Ambos controles de 7E quedan verificados.
La aplicación trabaja en gris sobre un máximo de 512 píxeles por eje.
Solo la media completa y vigente se puede encadenar. El ejemplo y los
recortes se limitan a inspección. Las sumas de caja complementan la
separabilidad de 4.5 y el suavizado de 4.6.1 sin cambiar su estado.
El siguiente bloque es 8B, Fourier.

## Seguimiento 8B

[PR #24](https://github.com/marting07/image-processing/pull/24) · [Revisión probada 170c3d1](https://github.com/marting07/image-processing/commit/170c3d157f8eefa2af2e0b4981056a5a0c0fcced) · [Comandos](laboratorio-8b.md#controles-reproducibles) · [fourier_examples](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/validation/reference.py#L351) · [Visor](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/app/fourier_study.py) · [Experimentos](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/lab/fourier_study.py)

Se verificaron los 39 controles de 5.1 a 5.8, incluidos los ejemplos.
Se preservan los estados iniciales de 23 pendientes, 5 parciales y 11 con
evidencia. Pasaron las 54 pruebas nuevas y el total de 493 a escalas 1× y 2×.
El recorrido con Ondas RGB comprobó las seis familias del visor. Cada
guía indica los datos, las predicciones y la forma de repetir la prueba.
Se mide el módulo de la diferencia compleja antes de cuantizar. Las
tolerancias son absolutas. Los índices y recuentos se comparan exactamente.

<a id="apartado-51"></a>

### 5.1 · Ortogonalidad y síntesis

Pendiente → **Verificado**. Los cinco tonos dieron 5 en su frecuencia y 0 en las demás. Se recuperó el periodo complejo con error < 10⁻⁹.

[harmonic_sum](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/harmonics.py#L13) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_orthogonality_and_period](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_harmonics.py#L19) · [Derivación y experimento](armonicos-8b.md#s51)

<a id="apartado-52"></a>

### 5.2 · Suma directa en una fila

Con evidencia → **Verificado**. La fila (2+3i, −1, 4i) dio X[0] = 1+7i. Las tres proyecciones coincidieron con la suma escalar a 10⁻⁹.

[transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [transform2d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L87) · [test_direct_row](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_harmonics.py#L30) · [Derivación y experimento](armonicos-8b.md#s52)

<a id="apartado-521"></a>

### 5.2.1 · Raíces y escala

Con evidencia → **Verificado**. Al transformar el mismo impulso en n = 1 se obtuvo (1, −i, −1, i) con la directa y (1, i, −1, −i)/4 con la inversa. Tolerancia 10⁻⁹.

[transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_roots_and_scale](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_harmonics.py#L42) · [Derivación y experimento](armonicos-8b.md#s521)

<a id="apartado-522"></a>

### 5.2.2 · Cuatro muestras

Pendiente → **Verificado**. (1, 4, 1, 1) dio (7, −3i, −3, 3i) y se recuperó con error < 10⁻⁹.

[transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_four_samples](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_harmonics.py#L47) · [test_profile_and_coefficients](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_study.py#L37) · [Derivación y experimento](armonicos-8b.md#s522)

<a id="apartado-523"></a>

### 5.2.3 · Pulso de nueve muestras

Pendiente → **Verificado**. Se verificaron los nueve prefijos a 10⁻⁹, desde la media 5/9 hasta el pulso completo, con X[k] calculado por cosenos.

[harmonic_sum](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/harmonics.py#L13) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_pulse_prefixes](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_harmonics.py#L52) · [Derivación y experimento](armonicos-8b.md#s523)

<a id="apartado-53"></a>

### 5.3 · FFT radix 2

Con evidencia → **Verificado**. Para N = 2, 4, 8, 16, 32 y 64 el error frente a la DFT y el de reconstrucción fueron < 10⁻⁹.

[transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_radix_two_matches_direct](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_harmonics.py#L66) · [Derivación y experimento](armonicos-8b.md#s53)

<a id="apartado-531"></a>

### 5.3.1 · Traza de ocho muestras

Pendiente → **Verificado**. La permutación y las tres etapas de cuatro mariposas coincidieron con el cálculo manual. X[0] = 37 y error frente a la DFT < 10⁻⁹.

[fft_stages](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L153) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_eight_butterflies](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_harmonics.py#L73) · [test_butterflies](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_study.py#L63) · [Derivación y experimento](armonicos-8b.md#s531)

<a id="apartado-532"></a>

### 5.3.2 · Coste al duplicar N

Pendiente → **Verificado**. De 32 a 64 muestras, los productos directos pasan de 1024 a 4096 y las mariposas de 80 a 192. Conteos exactos.

[operation_counts](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/harmonics.py#L28) · [fft_stages](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L153) · [test_doubling_cost](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_harmonics.py#L87) · [Derivación y experimento](armonicos-8b.md#s532)

<a id="apartado-533"></a>

### 5.3.3 · Caso base y mitades

Con evidencia → **Verificado**. N = 1 conservó 2i. La combinación par e impar coincidió a 10⁻⁹ y radix 2 rechazó N = 0, 3 y 9.

[fft_stages](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L153) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_base_split_and_sizes](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_harmonics.py#L95) · [Derivación y experimento](armonicos-8b.md#s533)

<a id="apartado-54"></a>

### 5.4 · Pares analíticos

Parcial → **Verificado**. Los 12 pares de 128 muestras coincidieron con la DFT. Error complejo máximo 1,4 × 10⁻¹² < 10⁻⁹.

[analytic_pair](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_pairs.py#L103) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_catalog](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_pairs.py#L27) · [test_leakage](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_pairs.py#L99) · [Derivación y experimento](pares-8b.md#s54)

<a id="apartado-541"></a>

### 5.4.1 · Exponencial compleja

Pendiente → **Verificado**. Se obtuvo el único pico previsto, X[5] = 128, con error < 10⁻⁹.

[analytic_pair](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_pairs.py#L103) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_exponential](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_pairs.py#L35) · [Derivación y experimento](pares-8b.md#s541)

<a id="apartado-542"></a>

### 5.4.2 · Seno

Pendiente → **Verificado**. Los dos picos previstos en 5 y 123 dieron −64j y 64j con error < 10⁻⁹.

[analytic_pair](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_pairs.py#L103) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_sine](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_pairs.py#L40) · [Derivación y experimento](pares-8b.md#s542)

<a id="apartado-543"></a>

### 5.4.3 · Coseno

Pendiente → **Verificado**. Se observaron solo los picos reales previstos de 64 en 5 y 123 con error < 10⁻⁹.

[analytic_pair](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_pairs.py#L103) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_cosine](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_pairs.py#L46) · [Derivación y experimento](pares-8b.md#s543)

<a id="apartado-544"></a>

### 5.4.4 · Impulso desplazado

Con evidencia → **Verificado**. El impulso en 3 dio módulo 1 y paso de fase −6π/128 rad en toda la rejilla, con error < 10⁻⁹.

[analytic_pair](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_pairs.py#L103) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_impulse](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_pairs.py#L52) · [Derivación y experimento](pares-8b.md#s544)

<a id="apartado-545"></a>

### 5.4.5 · Constante

Con evidencia → **Verificado**. Para a = 2 se obtuvo X[0] = 256 y magnitud < 10⁻⁹ en los otros 127 índices.

[analytic_pair](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_pairs.py#L103) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_constant](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_pairs.py#L59) · [Derivación y experimento](pares-8b.md#s545)

<a id="apartado-546"></a>

### 5.4.6 · Escalón truncado

Pendiente → **Verificado**. Desde n = 32 se obtuvo continua 96 y ceros en los múltiplos positivos de 4, con error < 10⁻⁹.

[analytic_pair](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_pairs.py#L103) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_step](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_pairs.py#L64) · [Derivación y experimento](pares-8b.md#s546)

<a id="apartado-547"></a>

### 5.4.7 · Caja

Pendiente → **Verificado**. La caja centrada dio continua 21 y ningún cero. La de ancho 16 dio los 15 ceros previstos en 8, 16, …, 120 con error < 10⁻⁹.

[analytic_pair](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_pairs.py#L103) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_box](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_pairs.py#L70) · [Derivación y experimento](pares-8b.md#s547)

<a id="apartado-548"></a>

### 5.4.8 · Ejemplos y fuga espectral

Pendiente → **Verificado**. Las tres señales dieron X₁[5] = −64j, X₂[32] = 1+j y X₃[0] = 129 con error < 10⁻⁹. Con 5,5 ciclos hay 128 magnitudes no nulas y máximos de ≈81,4894 en 5 y 6.

[analytic_pair](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_pairs.py#L103) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_examples](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_pairs.py#L82) · [test_leakage](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_pairs.py#L99) · [test_pairs_and_undefined_phase](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_study.py#L76) · [Derivación y experimento](pares-8b.md#s548)

<a id="apartado-55"></a>

### 5.5 · Propiedades de la Transformada Discreta de Fourier

Parcial → **Verificado**. Para el impulso en el origen de longitud 4 se obtuvieron cuatro unos al aplicar la directa y cuatro valores de 1/4 al aplicar la inversa al mismo impulso. Tolerancia 10⁻⁹.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_convention](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L20) · [Derivación y experimento](identidades-8b.md#s55)

<a id="apartado-551"></a>

### 5.5.1 · Periodicidad

Pendiente → **Verificado**. X[1] y X[5] dieron −2+2j por suma directa. Tolerancia 10⁻⁹.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_periodicity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L31) · [Derivación y experimento](identidades-8b.md#s551)

<a id="apartado-552"></a>

### 5.5.2 · Linealidad

Pendiente → **Verificado**. Con a=1+2j y b=−j la continua dio 12+20j. Tolerancia 10⁻⁹.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_linearity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L34) · [Derivación y experimento](identidades-8b.md#s552)

<a id="apartado-553"></a>

### 5.5.3 · Desplazamiento en tiempo

Parcial → **Verificado**. Retardos 3 y −1 con N=4 dieron −2−2j en k=1. Tolerancia 10⁻⁹.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_delay](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L37) · [Derivación y experimento](identidades-8b.md#s553)

<a id="apartado-554"></a>

### 5.5.4 · Desplazamiento en frecuencia

Pendiente → **Verificado**. La modulación movió la continua de 10 a k=2. Tolerancia 10⁻⁹.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_modulation](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L47) · [Derivación y experimento](identidades-8b.md#s554)

<a id="apartado-555"></a>

### 5.5.5 · Conjugación

Pendiente → **Verificado**. Con (0,j,0,0) se obtuvo (−j,−1,j,1). Tolerancia 10⁻⁹.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_conjugation](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L50) · [Derivación y experimento](identidades-8b.md#s555)

<a id="apartado-556"></a>

### 5.5.6 · Inversión en Tiempo

Pendiente → **Verificado**. La inversión conservó el origen y permutó k=1 y 3. Tolerancia 10⁻⁹.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_time_reversal](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L53) · [Derivación y experimento](identidades-8b.md#s556)

<a id="apartado-557"></a>

### 5.5.7 · Escalamiento en tiempo

Pendiente → **Verificado**. Escala 2 permutó cinco tonos y con N=4 dio (8,0,−4,0). Insertar ceros duplicó el espectro. Tolerancia 10⁻⁹.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_coprime_scale](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L57) · [test_folded_scale](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L63) · [test_zero_insertion](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L67) · [Derivación y experimento](identidades-8b.md#s557)

<a id="apartado-558"></a>

### 5.5.8 · Convolución

Con evidencia → **Verificado**. Con borde circular la continua dio 20j por ambas vías. Tolerancia 10⁻⁹.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [convolve](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/sequence_filter.py#L97) · [test_convolution](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L72) · [Derivación y experimento](identidades-8b.md#s558)

<a id="apartado-559"></a>

### 5.5.9 · Multiplicación

Pendiente → **Verificado**. En k=1 el producto dio 8 y la convolución espectral 32/4. Tolerancia 10⁻⁹.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [convolve](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/sequence_filter.py#L97) · [test_product](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L75) · [Derivación y experimento](identidades-8b.md#s559)

<a id="apartado-5510"></a>

### 5.5.10 · Diferenciación en Tiempo

Pendiente → **Verificado**. La diferencia periódica de la rampa dio (0,−4,−4,−4). Tolerancia 10⁻⁹.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_time_difference](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L78) · [Derivación y experimento](identidades-8b.md#s5510)

<a id="apartado-5511"></a>

### 5.5.11 · Diferenciación en Frecuencia

Pendiente → **Verificado**. En k=0 la diferencia dio 12+2j y la derivada −20j. Error máximo de derivada < 3·10⁻⁹ para N=4.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_frequency_difference](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L82) · [test_frequency_derivative](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L85) · [Derivación y experimento](identidades-8b.md#s5511)

<a id="apartado-5512"></a>

### 5.5.12 · Propiedades de Simetría de la transformada de Fourier

Parcial → **Verificado**. Continua 10 y Nyquist −2 reales. Simetría comprobada con N par e impar. Tolerancia 10⁻⁹.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_hermitian](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L89) · [Derivación y experimento](identidades-8b.md#s5512)

<a id="apartado-5513"></a>

### 5.5.13 · Relación de Parseval

Con evidencia → **Verificado**. Energía temporal 30, espectral 120/4 y caso complejo 26. Tolerancia 10⁻⁹.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_parseval](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L102) · [Derivación y experimento](identidades-8b.md#s5513)

<a id="apartado-5514"></a>

### 5.5.14 · Resumen de Propiedades

Pendiente → **Verificado**. 45 comparaciones de 15 opciones con N=1, 5 y 16 dentro de 10⁻⁹, derivada dentro de 10⁻⁴.

[identity](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_identities.py#L121) · [transform1d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L147) · [test_summary](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_identities.py#L106) · [test_identities_and_singleton](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_study.py#L91) · [Derivación y experimento](identidades-8b.md#s5514)

<a id="apartado-56"></a>

### 5.6 · Ejes y signo

Con evidencia → **Verificado**. La DFT del plano complejo de 2 × 3 dio continua 5+i. Las seis celdas coincidieron con la doble suma y la inversa recuperó las seis muestras a 10⁻¹².

[transform2d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L87) · [test_rectangular_definition](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_planes.py#L16) · [test_small_planes](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_study.py#L54) · [Derivación y experimento](laboratorio-8b.md#s56)

<a id="apartado-561"></a>

### 5.6.1 · Pasada intermedia

Parcial → **Verificado**. La matriz de 2 × 4 dio 2−2i en [1, 1] por filas y −4+4i tras las columnas. Se verificaron ambas matrices completas a 10⁻¹².

[row_pass](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_planes.py#L13) · [transform2d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L87) · [test_example_561](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_planes.py#L27) · [test_matrix_and_replacement](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_study.py#L102) · [Derivación y experimento](laboratorio-8b.md#s561)

<a id="apartado-57"></a>

### 5.7 · Plano complejo de 4 × 8

Con evidencia → **Verificado**. La FFT coincidió con la DFT a 10⁻¹⁰. Las dos inversas recuperaron la matriz compleja a 10⁻¹².

[transform2d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L87) · [row_pass](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_planes.py#L13) · [test_complex_reconstruction](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_planes.py#L37) · [Derivación y experimento](laboratorio-8b.md#s57)

<a id="apartado-571"></a>

### 5.7.1 · Dos picos de un coseno

Pendiente → **Verificado**. El coseno de 128 × 128 dio 8192 en [10, 20] y [118, 108] y cero en el resto a 10⁻⁹. La directa sin escala da N²/2 por pico.

[cosine_plane](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_planes.py#L22) · [transform2d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L87) · [test_cosine_peaks](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_planes.py#L47) · [Derivación y experimento](laboratorio-8b.md#s571)

<a id="apartado-572"></a>

### 5.7.2 · Recta espectral

Pendiente → **Verificado**. Con semilla 5712 y desplazamiento unitario a la derecha, las 4096 posiciones coincidieron con 64 A[u] si v+u es múltiplo de 64 y cero en otro caso a 10⁻⁹.

[shifted_rows](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_planes.py#L32) · [transform2d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L87) · [test_diagonal](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_planes.py#L54) · [Derivación y experimento](laboratorio-8b.md#s572)

<a id="apartado-58"></a>

### 5.8 · Convolución circular y lineal

Con evidencia → **Verificado**. Las matrices de 2 × 3 y 3 × 4 dieron 43 y 1 respectivamente en el origen. La suma directa y la inversa del producto espectral coincidieron a 10⁻¹². El impulso en [1, 1] desplazó ambos ejes y produjo la rampa de fase prevista.

[compare_convolution](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier_planes.py#L52) · [transform2d](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/image_processing/operations/fourier.py#L87) · [test_convolution_support](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_planes.py#L64) · [test_shifted_impulse](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_planes.py#L75) · [test_convolution_and_return](https://github.com/marting07/image-processing/blob/170c3d157f8eefa2af2e0b4981056a5a0c0fcced/tests/test_fourier_study.py#L117) · [Derivación y experimento](laboratorio-8b.md#s58)

**Pendientes y límites.** No queda un control abierto de 8B. Los perfiles
usan 16 muestras y los recortes llegan a 16 × 16. Solo se inspeccionan.
Las comparaciones reutilizan la convolución de 7C y el motor de Fourier
de la etapa 8. Las pruebas de regresión de filtrado siguen pasando. No cambia
el estado de los apartados de muestreo ni de filtrado. Sigue 8C, desde 5.9,
con el contraste de espectros al diezmar con y sin prefiltro.

## Seguimiento 8C

[PR #25](https://github.com/marting07/image-processing/pull/25) · [Revisión probada d24d198](https://github.com/marting07/image-processing/commit/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3) · [Controles reproducibles](laboratorio-8c.md#controles-reproducibles) · [sampling_examples](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/validation/reference.py#L392) · [Visor de muestreo](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/app/sampling.py) · [Gráficas](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/lab/sampling_study.py)

Los nueve controles de 5.9 a 5.10.5 conservan su clasificación de partida.
Las 34 pruebas nuevas y las 527 de la suite pasaron a escalas 1× y 2×.
El recorrido con Ondas RGB comprobó las ocho prácticas. Las guías enlazadas
detallan las predicciones, las convenciones y los pasos para repetir cada
ejemplo. Los errores son absolutos y se calculan antes de cuantizar. Se
verifican exactamente índices y nodos retenidos y se usa una tolerancia
de 10⁻⁹ para las comparaciones numéricas salvo indicación específica.

<a id="apartado-59"></a>

### 5.9 · Espectros antes y después del diezmado

Pendiente → **Verificado**. En 128 muestras con tonos de 5 y 27
ciclos y factor 4, el módulo en 5 pasó de 64 a 32 sin prefiltro y a 16 con él.
Con las longitudes respectivas, las amplitudes fueron 1, 2 y 1. La suma de
réplicas con fase coincidió para los 14 desfases de M = 2, 4 y 8 a menos de
2 × 10⁻¹³. En el tablero de 16 × 16 se obtuvo nivel 0 frente a 100, con
diferencia RMS de 100 en la rejilla de 4 × 4.

[decimate](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/sampling.py#L44) · [reduce_plane](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/decimation.py#L22) · [transform1d](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/fourier.py#L147) · [profile_charts](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/lab/sampling_study.py#L61) · [test_table_5_4](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling.py#L17) · [test_prefilter_before_folding](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling.py#L28) · [test_folding_with_offset](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling.py#L43) · [test_strict_cutoff_and_odd_length](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling.py#L60) · [test_checkerboard_alias](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_decimation.py#L14) · [test_rectangular_separable_reference](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_decimation.py#L25) · [test_boundary_and_precision](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_decimation.py#L39) · [test_profile_normalization](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_decimation.py#L49) · [test_grid_replacement_and_return](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling_window.py#L36) · [test_active_channel_and_small_region](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling_window.py#L59) · [Derivación y experimento](discreto-8c.md#s59)

[Control de imagen y bandas por eje](laboratorio-8c.md#de-la-rejilla-al-error)

<a id="apartado-591"></a>

### 5.9.1 · Nyquist y fase

Pendiente → **Verificado**. El coseno de 7,5 Hz a 30 muestras/s dejó dos
líneas conjugadas. A 15 muestras/s el pico sin normalizar dio 100, 50 y 0
para fases 0, π/3 y π/2. A 12,5 muestras/s la secuencia coincidió con la
de 5 Hz y fase opuesta.

[tone](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/sampling.py#L19) · [transform1d](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/fourier.py#L147) · [nyquist](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/lab/sampling_study.py#L97) · [test_nyquist_phase](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling.py#L65) · [test_alias_and_phase](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling_window.py#L90) · [Derivación y experimento](discreto-8c.md#s591)

<a id="apartado-592"></a>

### 5.9.2 · Tren discreto

Pendiente → **Verificado**. Con N = 150 y periodo 6 se obtuvieron seis
líneas de módulo 25 cada 25 casillas. Los desplazamientos 1 y 5 conservaron
ese módulo. Para la gaussiana con desviación 10, la DFT del producto con
el tren y la suma de réplicas difirieron menos de 4 × 10⁻¹⁵.

[pulse_train](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/sampling.py#L38) · [transform1d](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/fourier.py#L147) · [comb](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/lab/sampling_study.py#L124) · [test_pulse_spacing_scale_and_shift](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling.py#L76) · [test_gaussian_replicas](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling.py#L85) · [test_combs_and_copies](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling_window.py#L104) · [Derivación y experimento](discreto-8c.md#s592)

<a id="apartado-510"></a>

### 5.10 · Separación de réplicas

Pendiente → **Verificado**. Con B = 8 Hz y tasa 24 Hz quedaron 8 Hz de
separación. A 16 Hz los triángulos se tocaron en cero. En ambos casos se
recuperaron las 65 ordenadas de la banda central. A 16 Hz un seno de 8 Hz
también dio muestras nulas pese a alcanzar uno entre dos nodos.

[replicas](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/replicas.py#L60) · [copies](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/lab/sampling_study.py#L137) · [test_separation_and_touch](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_replicas.py#L12) · [test_nyquist_sine](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_replicas.py#L22) · [Derivación y experimento](replicas-8c.md#s510)

<a id="apartado-5101"></a>

### 5.10.1 · Serie periódica y líneas espectrales

Pendiente → **Verificado**. Para T = 0,25 s la señal de
referencia produjo líneas en −4, 0 y 4 Hz de pesos j, 3 y −j. La síntesis
de las líneas en 17 instantes tuvo error inferior a 10⁻¹⁵.

[periodic_lines](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/replicas.py#L23) · [lines](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/lab/sampling_study.py#L150) · [test_periodic_lines](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_replicas.py#L27) · [test_combs_and_copies](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling_window.py#L104) · [Derivación y experimento](replicas-8c.md#s5101)

<a id="apartado-5102"></a>

### 5.10.2 · Peine de Dirac y DFT finita

Pendiente → **Verificado**. T = 1/8 s dio una separación de 8 Hz y
peso 8 s⁻¹ por línea. En cambio, el registro discreto de ocho muestras a 32 Hz
dio magnitud 2 en los índices pares y cero en los impares.

[comb_lines](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/replicas.py#L40) · [transform1d](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/fourier.py#L147) · [lines](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/lab/sampling_study.py#L150) · [test_comb_and_finite_dft](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_replicas.py#L37) · [Derivación y experimento](replicas-8c.md#s5102)

<a id="apartado-5103"></a>

### 5.10.3 · Superposición de copias

Pendiente → **Verificado**. Al pasar de 24 a 16 y a 12 muestras/s, el
solape para B = 8 Hz fue 0, 0 y 4 Hz. El error máximo en banda de la suma
normalizada fue 0, 0 y 0,5 en el barrido de 289 frecuencias.

[replicas](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/replicas.py#L60) · [copies](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/lab/sampling_study.py#L137) · [test_overlap](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_replicas.py#L46) · [test_many_copies](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_replicas.py#L60) · [test_combs_and_copies](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling_window.py#L104) · [Derivación y experimento](replicas-8c.md#s5103)

<a id="apartado-5104"></a>

### 5.10.4 · Interpolación sinc truncada

Pendiente → **Verificado**. Error cero en los nodos de −9 a 9
con radios 1, 2 y 10. Con (1, 2, 3, 4) y posición −0,5, el radio 1 dio
10/π y el radio 2 restó 10/(3π). Coincidieron los nodos retenidos del perfil
con desfase.

[sinc](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/sinc.py#L10) · [interpolate](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/sinc.py#L34) · [profile_charts](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/lab/sampling_study.py#L61) · [test_cardinal_kernel_and_periodic_nodes](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sinc.py#L17) · [test_signed_weights_and_wrap](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sinc.py#L24) · [test_profile_and_sparse_spectrum](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling_window.py#L75) · [Derivación y experimento](sinc-8c.md#s5104)

<a id="apartado-5105"></a>

### 5.10.5 · Tres ejemplos de las páginas 125 a 128

Pendiente → **Verificado**. El primer ejemplo dio umbrales
de Nyquist de 4000 y 200 Hz. Para sen²(10πt) las dos DFT de 128 muestras
tuvieron continua 64 y pares de −32 en 25 y 103 o en 50 y 78.
Con radios de 4 y 64 el RMSE en 128 puntos medios bajó de 0,040277384 a
0,003287560 con T = 5/256 s y de 0,070880706 a 0,005776912 con T = 5/128 s.
En este último caso el código impreso dio 0,886505, 0,928864 y 0,402455
en T, 1,5T y 2T, como la tabla a seis decimales. En 1,5T el error de la
ventana fija fue 3,29 × 10⁻⁸, diferente del de la ventana centrada.

[squared_sine](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/sinc.py#L53) · [squared_sine_samples](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/sinc.py#L58) · [printed_interpolate](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/sinc.py#L46) · [interpolate](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/sinc.py#L34) · [transform1d](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/operations/fourier.py#L147) · [sinc_example](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/image_processing/lab/sampling_study.py#L164) · [test_example_1_nyquist](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sinc.py#L50) · [test_example_2_spectra](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sinc.py#L67) · [test_midpoint_rmse](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sinc.py#L75) · [test_example_3_fixed_window](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sinc.py#L90) · [test_sinc_window](https://github.com/marting07/image-processing/blob/d24d19852c7fc9c00ddf48d31b65446ea8bbadb3/tests/test_sampling_window.py#L118) · [Derivación y experimento](sinc-8c.md#s5105)

**Pendientes y límites.** Se cumplieron los nueve criterios de 8C.
La extensión periódica y el corte ideal son supuestos de la práctica.
Los recortes y perfiles se inspeccionan sin sustituir la entrada. Se
reutilizan las señales de 7B y la DFT de 8B, cuyos controles siguen
pasando sin cambios de estado. Sigue 8D con las transformadas coseno,
desde 6.1. El flujo óptico permanece en pausa.

## Seguimiento 8D

[PR #26](https://github.com/marting07/image-processing/pull/26) · [Revisión probada 7470803](https://github.com/marting07/image-processing/commit/74708038e02b19afb71b1bcf8e943152946426b7) · [Controles reproducibles](laboratorio-8d.md#controles-reproducibles) · [cosine_examples](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/validation/reference.py#L432) · [Comparación](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/app/cosine.py) · [Ejemplos](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/app/cosine_examples.py)

En 6.1–6.2.5 se conserva el estado de partida en la quinta columna.
Las nueve filas incorporan la verificación en la columna de evidencia.
Pasaron las 560 pruebas (33 nuevas) a escalas 1× y 2× y el recorrido de
Ondas RGB. Los errores de reconstrucción se miden antes de redondear.
Se usa tolerancia absoluta de 10⁻⁹ para los ejemplos en doble precisión.
Las cifras impresas se cotejan con su propia precisión.

<a id="apartado-61"></a>

### 6.1 · Extensión par de periodo impar

Pendiente → **Verificado**. El reflejo de (1, 2, 3, 4) produjo
(1, 2, 3, 4, 4, 3, 2). El máximo de la diferencia compleja entre la DFT
y la extensión de la suma (6.28) fue 2,89 × 10⁻¹⁵ en el periodo entero.

[even_extension](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct.py#L30) · [odd_cosine](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct.py#L36) · [transform1d](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/fourier.py#L147) · [odd](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/lab/cosine_examples.py#L33) · [test_odd_extension](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct.py#L19) · [Derivación y experimento](bases-8d.md#s61)

<a id="apartado-611"></a>

### 6.1.1 · Inversa del periodo impar

Pendiente → **Verificado**. Con el factor 1/7 de (6.29)
se recuperaron los extremos 1 y 4. El error máximo sobre las cuatro
muestras fue 4,44 × 10⁻¹⁶.

[odd_cosine](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct.py#L36) · [odd](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/lab/cosine_examples.py#L33) · [test_odd_inverse_endpoints](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct.py#L28) · [Derivación y experimento](bases-8d.md#s611)

<a id="apartado-612"></a>

### 6.1.2 · Ejemplo de la página 132

Pendiente → **Verificado**. Las dos vías dieron 19,
−5,04892, −0,307979 y −0,643104 al redondear como en el ejemplo. La
inversión se verificó sobre los valores completos antes del redondeo.

[odd_cosine](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct.py#L36) · [transform1d](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/fourier.py#L147) · [odd](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/lab/cosine_examples.py#L33) · [test_example_612](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct.py#L36) · [test_odd_extension_and_noise](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_cosine_examples.py#L53) · [Derivación y experimento](bases-8d.md#s612)

<a id="apartado-62"></a>

### 6.2 · DCT-II y normalización

Pendiente → **Verificado**. Con (1, 2, 3, 4) la continua de (6.31)
fue 20 y la de la base ortonormal fue 5. Al compensar la fase del reflejo
de longitud 8 y ajustar las escalas, la diferencia máxima respecto de la
proyección directa fue 1,05 × 10⁻¹⁵.

[basis](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct.py#L71) · [dct](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct.py#L104) · [dct_ii_from_dft](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct.py#L49) · [profile](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/lab/cosine_examples.py#L16) · [test_phase_and_scale_631](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct.py#L44) · [Derivación y experimento](bases-8d.md#s62)

<a id="apartado-621"></a>

### 6.2.1 · Inversa de la DCT-II

Pendiente → **Verificado**. Al invertir se obtuvo un error máximo
de 8,88 × 10⁻¹⁶ en (3, 3, 3, 3) y 3,55 × 10⁻¹⁵ en (1, −3, 5, 0, 8).
La guía explica la corrección a (6.33) con la media muestra y el peso
de la continua en la escala de (6.31).

[dct](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct.py#L104) · [basis](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct.py#L71) · [profile](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/lab/cosine_examples.py#L16) · [test_inverse_ii](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct.py#L56) · [Derivación y experimento](bases-8d.md#s621)

<a id="apartado-622"></a>

### 6.2.2 · Cuatro bases y sus pares inversos

Pendiente → **Verificado**. I e IV son autoinversas.
II y III son traspuestas entre sí. Con N = 4 se conservó energía 30 y
los máximos de ortogonalidad y reconstrucción fueron 4,44 × 10⁻¹⁶ y
1,78 × 10⁻¹⁵. La guía distingue las escalas y pesos de la tabla impresa.
La I requiere dos muestras como mínimo.

[basis](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct.py#L71) · [dct](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct.py#L104) · [profile](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/lab/cosine_examples.py#L16) · [test_four_bases](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct.py#L69) · [test_known_weights](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct.py#L88) · [test_profile_position_and_types](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_cosine_examples.py#L29) · [Derivación y experimento](bases-8d.md#s622)

<a id="apartado-623"></a>

### 6.2.3 · Filtrado de una sinusoidal

Pendiente → **Verificado**. Para 64 muestras de sen(0,5n)
con desviación típica 0,3 y semilla 623, conservar k de 0 a 15 redujo
el RMSE de 0,322951 a 0,158584. El pico observado en k = 11 se distingue
de los índices teóricos 9,6859 y 10,1859 de las dos convenciones.

[denoise](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct_noise.py#L27) · [dct](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct.py#L104) · [noise](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/lab/cosine_examples.py#L50) · [test_example_623](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct_noise.py#L16) · [test_frequency_grid](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct_noise.py#L31) · [test_cutoff](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct_noise.py#L42) · [Derivación y experimento](ruido-8d.md#s623)

<a id="apartado-624"></a>

### 6.2.4 · Separabilidad en dos dimensiones

Pendiente → **Verificado**. En el plano 3 × 5 con 1 a 15
por filas, las pasadas por columnas y luego por filas difirieron de la suma
doble en 3,55 × 10⁻¹⁵ como máximo. Invertir el orden cambió el resultado
en 7,11 × 10⁻¹⁵. El máximo de reconstrucción fue 4,44 × 10⁻¹⁵. La suma
doble de referencia admite hasta 16 muestras por eje.

[direct2d](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct_planes.py#L98) · [passes](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct_planes.py#L91) · [dct2d](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct_planes.py#L84) · [rectangular](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/lab/cosine_examples.py#L62) · [test_rectangular_passes_and_direct_sum](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct_planes.py#L18) · [test_fast_signed_plane_and_energy](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct_planes.py#L46) · [test_matrix_order_and_return_to_profile](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_cosine_examples.py#L74) · [Derivación y experimento](planos-8d.md#s624)

<a id="apartado-625"></a>

### 6.2.5 · Figura 6.17 y bloques de 8 × 8

Pendiente → **Verificado**. Con la rampa 8 × 16 al 10 %,
la figura independiente retuvo 13 de 128 posiciones (RMSE 37,61045).
La comparación retuvo 12 en cada ruta (9,375 %) con RMSE global 37,95814
y por bloques 38,01738. Se comprobó la energía de 1 a 100 % y la recuperación
al 100 %. En Ondas RGB de 512 × 512 se conservaron 24 576 posiciones por
método frente a 26 214 en la figura independiente al 10 %.

[prepare](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct_compression.py#L67) · [compare](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct_compression.py#L154) · [global_only](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/operations/dct_compression.py#L146) · [render](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/image_processing/lab/dct_study.py#L33) · [test_figure_617_and_block_budgets](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct_compression.py#L18) · [test_parseval_and_nested_masks_on_full_support](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct_compression.py#L48) · [test_reflection_crop_and_original_metrics](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_dct_compression.py#L60) · [test_comparison_and_figure](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_cosine_window.py#L45) · [test_complete_channel_only](https://github.com/marting07/image-processing/blob/74708038e02b19afb71b1bcf8e943152946426b7/tests/test_cosine_window.py#L101) · [Derivación y experimento](compresion-8d.md#s625)

**Pendientes y límites.** Se cumplieron los nueve criterios de 8D.
Las comprobaciones de Fourier, muestreo y encadenamiento siguen pasando
sin cambiar su cobertura. Las fracciones miden posiciones. La cuantización
y la codificación de archivos quedan fuera de la práctica. En 8E se
compararán las wavelets con la DCT a igual fracción retenida. El flujo
óptico permanece en pausa.

## Seguimiento 8E

[PR #27](https://github.com/marting07/image-processing/pull/27) · [Revisión probada 4dd2313](https://github.com/marting07/image-processing/commit/4dd23138e7a7ac15d11e534da0bfee7df64418c2) · [Controles reproducibles](laboratorio-8e.md#controles-reproducibles) · [wavelet_examples](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/validation/reference.py#L473) · [Señal](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/app/wavelet_signal.py) · [Visor 2D](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/app/wavelets.py) · [study](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/lab/wavelet_study.py#L34)

Las seis filas 6.3–6.3.5 incorporan su estado vigente en Evidencia sin
modificar el estado histórico. Pasaron 590 pruebas, incluidas 30 nuevas,
a escalas 1× y 2×. El recorrido público usa Ondas RGB. Se repitió con la
copia local de Lena sin publicar archivos ni resultados derivados de ella.

<a id="apartado-63"></a>

### 6.3 · Análisis y submuestreo

Pendiente → **Verificado**. En (0, 1) la semisuma fue 0,5 y
la semidiferencia −0,5. Sobre 24 muestras, cada aproximación coincidió
con el promedio independiente por bloques de 2, 4 y 8 muestras dentro de
10⁻¹². Se divide únicamente la aproximación, conservando los detalles.

[haar_analysis](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/operations/wavelet.py#L28) · [test_filter_phase](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet.py#L23) · [test_block_means_and_roundtrip](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet.py#L51) · [Derivación y experimento](senal-8e.md#s63)

<a id="apartado-631"></a>

### 6.3.1 · Dos lecturas del ejemplo

Pendiente → **Verificado**. Con la última muestra 16 del
cuadro 6.5 se obtuvo (35, −3, 16, 10, 8, −8, 0, 12). Al sustituirla por
el 10 del enunciado, el primer coeficiente pasó a 34,25 y el último a
15. El selector permite comprobar ambas variantes nivel a nivel.

[haar_analysis](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/operations/wavelet.py#L28) · [test_table_65](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet.py#L28) · [test_text_ending_in_ten](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet.py#L34) · [test_steps_and_alternative_ending](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet_signal.py#L33) · [Derivación y experimento](senal-8e.md#s631)

<a id="apartado-632"></a>

### 6.3.2 · Síntesis de las ocho muestras

Pendiente → **Verificado**. Se invirtieron exactamente
las tres filas del cuadro 6.6 y el impulso en la última posición. Su
detalle final de −0,5 restituye el impulso en el índice 7. Se usa la
inversa de la semisuma y semidiferencia, con factor 1/(2c) para c = ½.

[haar_synthesis](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/operations/wavelet.py#L48) · [test_table_66](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet.py#L40) · [test_end_impulse](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet.py#L45) · [Derivación y experimento](senal-8e.md#s632)

<a id="apartado-633"></a>

### 6.3.3 · Umbral de los detalles

Pendiente → **Verificado**. Con última muestra 16 y tres niveles,
anular los detalles de magnitud menor o igual a 0, 4 y 9 dejó 7, 6 y 4
valores no nulos de 8. El RMSE fue 0, 3 y √41 respectivamente. El cero
del vector inicial de coeficientes ya estaba presente. Se conserva la
aproximación incluso por debajo del umbral.

[threshold_details](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/operations/wavelet.py#L65) · [count_nonzero](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/operations/wavelet.py#L79) · [signal_rmse](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/operations/wavelet.py#L84) · [test_compression](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet.py#L63) · [test_inclusive_threshold_preserves_all_approximations](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet.py#L80) · [test_threshold_at_detail_magnitude](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet_signal.py#L65) · [Derivación y experimento](senal-8e.md#s633)

<a id="apartado-634"></a>

### 6.3.4 · Haar ortonormal en dos dimensiones

Pendiente → **Verificado**. Una constante de 3 y
patrones alternantes de amplitud 3 aislaron LL, Hx (franjas verticales),
Hy (horizontales) y HH (damero), con 6 en la banda activa y cero en el
resto. Se documenta el signo frente al listado Java. En el plano 16 × 24
el error máximo de inversión fue 2,84 × 10⁻¹³ hasta el nivel 3. La
desviación relativa de energía quedó por debajo de 10⁻¹².

[wavelet2d](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/operations/wavelet_planes.py#L62) · [band_at](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/operations/wavelet_planes.py#L24) · [test_four_bands](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet_planes.py#L32) · [test_signs_and_impulses](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet_planes.py#L42) · [test_rectangular_levels_and_energy](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet_planes.py#L54) · [test_maximum_depth_and_band_boundaries](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet_planes.py#L71) · [Derivación y experimento](planos-8e.md#s634)

<a id="apartado-635"></a>

### 6.3.5 · Máscaras de la figura 6.20 y comparación con 8D

Pendiente → **Verificado**. En la rampa
8 × 16, conservar solo LL retuvo 32, 8 y 2 posiciones. El RMSE de Haar
fue 27,463612, 47,023930 y 66,627697. Al nivel 3, con dos posiciones,
la DCT global dio 67,113610 y la DCT por bloques 66,627697. Se comprobó
la igualdad de las medias de 8 × 8 con la continua de cada bloque.
En Ondas RGB de 512 × 512, los tres niveles recuperaron todos los píxeles
con todas las bandas, con error máximo inferior a 10⁻⁹ antes de redondear.
El recorrido local de referencia verificó las mismas condiciones.

[compress](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/operations/wavelet_compression.py#L29) · [apply_mask](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/operations/compression.py#L43) · [measure](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/operations/compression.py#L60) · [compare_count](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/image_processing/operations/dct_compression.py#L106) · [test_figure_620](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet_compression.py#L20) · [test_equal_positions_and_input](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet_compression.py#L40) · [test_keep_oriented_band](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet_compression.py#L62) · [test_reflection_and_zero_energy](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet_compression.py#L73) · [test_comparison_and_chain](https://github.com/marting07/image-processing/blob/4dd23138e7a7ac15d11e534da0bfee7df64418c2/tests/test_wavelet_window.py#L66) · [Derivación y experimento](laboratorio-8e.md#s635)

**Pendientes y límites.** Se cumplieron los seis criterios de 8E. El
motor 2D admite hasta nueve niveles en 512 × 512. El visor reproduce
los tres de la figura. La comparación cuenta posiciones en un soporte
común, incluidas las de valor cero. No estima el tamaño codificado.
Se revalidaron las dos DCT y el encadenamiento tras compartir las
métricas con 8D, sin cambios de estado en esos apartados. Sigue 9B,
bandas y orientación. El flujo óptico permanece en pausa.

## Seguimiento 9B

[PR #28](https://github.com/marting07/image-processing/pull/28) · [Revisión probada 4d29cb4](https://github.com/marting07/image-processing/commit/4d29cb47409aa4bc9f04488485cdc0a13810dbd9) · [Controles reproducibles](laboratorio-9b.md#controles-reproducibles) · [band_examples](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/validation/reference.py#L511) · [Visor de imágenes](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/app/orientation.py) · [Visor de señales](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/app/band_signals.py)

Las filas 7.1–7.3 mantienen sus referencias iniciales y añaden mediciones.
En 7.4–7.5.1 y 7.7–7.8 se verificaron siete filas antes pendientes. Se
conserva la columna de partida. Pasaron 618 pruebas (28 nuevas) a escalas
1× y 2× y los recorridos con Ondas RGB y la referencia privada local.
Las magnitudes se comparan antes de cuantizar. Los ejemplos numéricos
de este registro se reproducen con datos sintéticos.

<a id="apartado-71"></a>

### 7.1 · Paso bajo

Con evidencia → **Verificado**. En el plano periódico 4 × 8 las cinco familias
conservaron 128. En los tonos de 0,25 y 0,5 ciclos/píxel, la media 3 × 3
dio ganancias con signo 1/3 y −1/3. La binomial dio 1/2 y 0. La guía
repite también la media de dos muestras y precisa el índice del escalón.

[convolve](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/sequence_filter.py#L97) · [spatial_filter](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/spatial_filter.py#L18) · [frequency_response](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/frequency_filter.py#L41) · [filter_plane](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/lab/filtering.py#L50) · [test_periodic_two_tap_examples](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_filter_gains.py#L29) · [test_constant_and_complementary_tones](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_filter_gains.py#L39) · [Derivación y experimento](ganancias-9b.md#s71)

<a id="apartado-72"></a>

### 7.2 · Paso alto

Con evidencia → **Verificado**. Las cinco altas anularon la constante. El complemento
de la media dio ganancias 2/3 y 4/3 en los dos tonos. La suma compleja de
bajas y altas recuperó el plano con error máximo de 1,42 × 10⁻¹⁴. El
desplazamiento de gris del visor solo interviene al presentar los datos.

[convolve](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/sequence_filter.py#L97) · [frequency_response](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/frequency_filter.py#L41) · [apply_response](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/frequency_filter.py#L95) · [filter_plane](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/lab/filtering.py#L50) · [test_periodic_two_tap_examples](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_filter_gains.py#L29) · [test_constant_and_complementary_tones](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_filter_gains.py#L39) · [Derivación y experimento](ganancias-9b.md#s72)

<a id="apartado-73"></a>

### 7.3 · Corte de Butterworth

Con evidencia → **Verificado**. Para órdenes 1, 2, 4 y 8 la amplitud
en el corte fue 0,5. Al doble del corte pasó de 1/5 a 1/65537.
Se comprobó la convención de amplitud de la etapa 9 con tolerancia
10⁻¹⁰. La guía explica el 0,5 de potencia de los apuntes, que equivale
a una amplitud de 1/√2.

[frequency_response](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/frequency_filter.py#L41) · [filter_plane](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/lab/filtering.py#L50) · [test_butterworth_order_and_cutoff](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_filter_gains.py#L72) · [Derivación y experimento](ganancias-9b.md#s73)

<a id="apartado-74"></a>

### 7.4 · Seleccionar una banda

Pendiente → **Verificado**. En 64 muestras de una mezcla de
4, 12 y 24 Hz a 64 Hz de muestreo, el par conjugado centrado en ±12 con
σ = 0,5 recuperó el tono central con RMSE de 1,77 × 10⁻¹⁵. La ganancia
de paso fue 0, 1 y 0 dentro de 10⁻¹².

[band_gain](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/bands.py#L33) · [split_bands](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/bands.py#L59) · [oriented_gain](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/oriented_band.py#L21) · [example](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/lab/band_signals.py#L24) · [study](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/lab/band_signals.py#L48) · [test_pass_and_notch_on_three_tones](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_bands.py#L45) · [test_periodicity_overlap_and_self_conjugate_centers](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_bands.py#L29) · [test_periodic_pair](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_orientation.py#L16) · [Derivación y experimento](bandas-9b.md#s74)

<a id="apartado-741"></a>

### 7.4.1 · Seno de frecuencia angular 10

Pendiente → **Verificado**. Con 64 muestras, Ts = 0,05 s,
ruido de varianza 0,3 y semilla 741, el centro fue 5,092958. Con σ = 0,5
el RMSE bajó de 0,516309 a 0,153538. Con σ = 2 se obtuvo 0,179228 y al
mover dos posiciones el centro inicial se obtuvo 0,703647.

[tone_bin](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/bands.py#L17) · [band_gain](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/bands.py#L33) · [example](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/lab/band_signals.py#L24) · [study](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/lab/band_signals.py#L48) · [test_fractional_tone_shift_and_width](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_bands.py#L55) · [test_adjust_and_restore](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_band_signals.py#L36) · [Derivación y experimento](bandas-9b.md#s741)

<a id="apartado-75"></a>

### 7.5 · Gabor en cuadratura

Pendiente → **Verificado**. Con un tono complejo de 1/8 de ciclo
por muestra, fase 0,37 y σ espacial 2, la ganancia en sintonía fue 1.
El máximo de la diferencia compleja fue inferior a 10⁻¹³. Con la
portadora opuesta el módulo bajó a 0,007066771.

[kernel1d](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/gabor.py#L11) · [gabor1d](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/gabor.py#L55) · [test_kernel_quadrature](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_gabor.py#L12) · [test_tone_gain_and_phase](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_gabor.py#L22) · [test_nyquist](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_gabor.py#L32) · [Derivación y experimento](gabor-9b.md#s75)

<a id="apartado-751"></a>

### 7.5.1 · Orientación en dos ejes

Pendiente → **Verificado**. En cos(2π(x−y)/8) de 16 × 16,
el módulo en el origen fue 0,500024970 con normal (1/8, −1/8) y
0,007066771 con (1/8, 1/8). Para ambas la diferencia máxima entre la suma
doble y las dos pasadas fue inferior a 2,5 × 10⁻¹⁶. Se usa borde circular
y se trunca la envolvente a radio ceil(3σ).

[gabor2d](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/gabor.py#L88) · [study](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/lab/orientation.py#L40) · [test_stripe_orientation](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_gabor.py#L37) · [test_direct_matches_separable](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_gabor.py#L48) · [test_periodic_impulse](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_gabor.py#L59) · [test_gabor_and_reference](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_orientation_window.py#L64) · [Derivación y experimento](gabor-9b.md#s751)

<a id="apartado-77"></a>

### 7.7 · Conversión de unidades

Pendiente → **Verificado**. Para 128 muestras a 800 Hz, −100 Hz
dio k = −16. En una matriz 20 × 30, (0,25, −0,125) ciclos/píxel dio
(u,v) = (7,5, −2,5). La máscara conserva el centro fraccionario y el
signo en ejes impares y rectangulares.

[tone_bin](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/bands.py#L17) · [image_bins](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/bands.py#L27) · [oriented_gain](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/oriented_band.py#L21) · [tuning](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/lab/orientation.py#L25) · [test_signed_units_and_rectangular_shape](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_bands.py#L12) · [test_fractional_center_and_odd_shape](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_orientation.py#L45) · [test_defaults_and_rotation](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_orientation_window.py#L45) · [Derivación y experimento](bandas-9b.md#s77)

<a id="apartado-771"></a>

### 7.7.1 · Recuperar 100 Hz

Pendiente → **Verificado**. Para N = 128 y semilla 771, al pasar de
800 a 1600 muestras/s el máximo positivo se desplazó de 16 a 8.
Con σ = 0,5 los RMSE fueron 0,035844 y 0,076046 respectivamente frente
a 0,541791 en la entrada.

[tone_bin](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/bands.py#L17) · [split_bands](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/bands.py#L59) · [example](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/lab/band_signals.py#L24) · [study](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/lab/band_signals.py#L48) · [test_recover_100_hz](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_bands.py#L68) · [test_sampling_and_switch_to_shorter_example](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_band_signals.py#L47) · [Derivación y experimento](bandas-9b.md#s771)

<a id="apartado-78"></a>

### 7.8 · Rechazo de banda

Pendiente → **Verificado**. El complemento suprimió 12 Hz y conservó
4 y 24 Hz a 10⁻¹². La suma de las dos inversas difirió de la entrada
en 4,44 × 10⁻¹⁶ como máximo. En el patrón 8 × 16, girar la normal 90°
intercambió la trama eliminada y la conservada sin eliminar la constante
de 120, con tolerancia 10⁻¹⁰.

[split_bands](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/bands.py#L59) · [oriented_gain](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/oriented_band.py#L21) · [apply_response](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/operations/frequency_filter.py#L95) · [study](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/image_processing/lab/orientation.py#L40) · [test_pass_and_notch_on_three_tones](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_bands.py#L45) · [test_oriented_notch](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_orientation.py#L27) · [test_promote_current_notch_only](https://github.com/marting07/image-processing/blob/4d29cb47409aa4bc9f04488485cdc0a13810dbd9/tests/test_orientation_window.py#L84) · [Derivación y experimento](bandas-9b.md#s78)

**Pendientes y límites.** Se cumplieron los diez criterios de 9B.
La envolvente de Gabor es isotrópica y puede dejar pasar continua.
Se reutilizan las transformadas, la convolución y el visor de Fourier
sin modificar la cobertura de esos temas. El apartado 7.6, restauración
con Wiener, sigue pendiente para 9C. El flujo óptico permanece en pausa.

## Seguimiento 9C

[PR #29](https://github.com/marting07/image-processing/pull/29) · [Código y pruebas](https://github.com/marting07/image-processing/commit/160fa0b851660b51f482bec09e392dcf2ccfb3fe) · 640 pruebas.
Se conserva la columna de diagnóstico inicial. La evidencia nueva corresponde a 7.6,
página 159. Reutiliza la convolución circular y las transformadas de Fourier ya
verificadas. Los filtros de orientación y los apartados de 9D conservan su estado.

<a id="apartado-76"></a>
### 7.6 · Filtro de Wiener

Pendiente → **Verificado**. La [derivación](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/docs/wiener-9c.md) desarrolla
las ecuaciones 7.41 y 7.42. La [práctica reproducible](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/docs/laboratorio-9c.md)
incluye condiciones de borde, parámetros, controles y comandos.

- **Observación fija.** [degrade](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/image_processing/operations/degradation.py#L23) y [prepare](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/image_processing/lab/restoration.py#L53)
aplican el núcleo conocido, suman ruido sin recortar y calculan Y.
[test_impulse_response_and_convolution_match_manual_transforms](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/tests/test_degradation.py#L27) contrasta
el impulso y la convolución con las transformadas manuales.
[test_noise_is_reproducible_unclipped_and_added_after_blurring](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/tests/test_degradation.py#L46) comprueba
el orden y la repetición por semilla.
- **Estimación.** [restore_spectrum](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/image_processing/operations/wiener.py#L26), [laplacian_response](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/image_processing/operations/wiener.py#L92)
y [restore](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/image_processing/lab/restoration.py#L83) calculan ganancia,
inversa y errores. En [test_noisy_pair](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/tests/test_wiener.py#L34) el RMSE pasa de 1 a 2 con la
inversión directa y a 0 con β = 1/256 para ese ruido. [test_complex_adjoint_and_constant_penalty](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/tests/test_wiener.py#L11)
comprueba el conjugado. [test_denominator_threshold_and_regularized_zero](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/tests/test_wiener.py#L51)
protege tres de cuatro denominadores con γ = 0, incluida la igualdad a 10⁻¹².
- **Comprobación independiente.** En [test_mean_with_checkerboard_noise](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/tests/test_restoration_reference.py#L21)
el RMSE observado de 42,61455 baja a 36 con la inversa y a 18,62472 con γ = 1/27.
En [test_binomial_cannot_recover_horizontal_nyquist](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/tests/test_restoration_reference.py#L52)
la inversa protege 11 posiciones y el RMSE sube de 26 a 30. La frecuencia anulada
se pierde también con γ = 1/4.
- **Laboratorio.** En [test_waves_regularization](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/tests/test_restoration.py#L15), Ondas RGB en gris,
64 × 64, binomial 5 × 5, σ = 2 y semilla 76, el laplaciano con β = 0,01 reduce
el RMSE de 5,28885 a 3,89277 y eleva el PSNR de 33,66 a 36,33 dB.
[test_reference_only_changes_metrics](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/tests/test_restoration.py#L29) comprueba que cambiar la referencia
no modifica la estimación. El [visor](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/image_processing/app/restoration.py),
[test_observation_and_selection](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/tests/test_restoration_window.py#L45) y el recorrido
[restoration_example](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/validation/reference.py#L541) contrastan
la misma observación al cambiar de operador. [test_promote_only_current_reconstruction](https://github.com/marting07/image-processing/blob/160fa0b851660b51f482bec09e392dcf2ccfb3fe/tests/test_restoration_window.py#L71)
verifica cancelación, reintento y encadenamiento explícito.

**Límites y pendientes.** El núcleo es uniforme y conocido, el borde periódico y
la regularización manual. Quedan fuera de 7.6 la estimación ciega del núcleo y
la selección automática del parámetro. El siguiente bloque es 9D, apartados 7.9–7.10.

## Seguimiento 9D

[PR #30](https://github.com/marting07/image-processing/pull/30) · [Código y pruebas](https://github.com/marting07/image-processing/commit/a527c7d99046760423fe390e2205dd59d17969eb) · 672 pruebas.
Se conserva el diagnóstico inicial. La [guía de laboratorio](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/docs/laboratorio-9d.md)
y los [controles calculados a mano](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/docs/controles-9d.md) incluyen
los comandos y resultados para ambos apartados. El [visor](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/image_processing/app/local_filters.py)
y el recorrido [local_filters](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/validation/reference.py#L641) comprueban
la figura 7.26 y los pasos binarios sobre el plano activo. Se reutilizan la extracción
de canales y el umbral inclusivo sin cambiar sus criterios de cierre.

<a id="apartado-79"></a>
### 7.9 · Filtro de mediana (p. 164)

Pendiente → **Verificado**. [impulse_noise](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/image_processing/operations/median.py#L33) genera dos
uniformes por píxel. [compare_filters](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/image_processing/operations/median.py#L123) aplica media y mediana
sobre las mismas muestras. [window_values](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/image_processing/operations/median.py#L111) y
[_quicksort](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/image_processing/operations/median.py#L76) permiten inspeccionar el orden descendente.
[median_study](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/image_processing/lab/local_filters.py#L52) mide
RMSE antes de cuantizar la media.

- **Figura 7.26.** En gris, con probabilidad del 1 %, semilla 79 y ventana
3 × 3, el recorrido de 512 × 512 registra 1291 impulsos de sal y 1234 de
pimienta. [test_waves_fixed_seed](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/tests/test_local_filters.py#L13) reproduce con Ondas RGB
de 64 × 64, en la misma configuración, un RMSE de 14,31966 con ruido,
5,63609 con la media y 2,49976 con la mediana. Se mantiene la realización
al cambiar el tamaño. [test_rmse_before_quantization](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/tests/test_local_filters.py#L25)
comprueba el redondeo y [test_selected_window_and_noise](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/tests/test_local_filters_window.py#L46)
la selección compartida y la semilla.
- **Ventana y contraste.** [test_contrast_after_two_impulses](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/tests/test_filters_9d.py#L12)
conserva un salto de 180 en la fila central con la mediana, frente a 35/3
con la media. [test_descending_order_and_lower_median_on_clipped_edges](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/tests/test_median.py#L47)
verifica que la esquina [9, 8, 2, 1] produce mediana 2 y media 5.
- **Límite.** Se recorta la ventana al área válida y se elige el índice n // 2.
Una mayoría local distinta en el borde puede desplazar un escalón. La semilla
fija permite repetir el ensayo, sin presuponer los sorteos originales del libro.

<a id="apartado-710"></a>
### 7.10 · Filtro binario (p. 166)

Pendiente → **Verificado**. [binary_study](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/image_processing/lab/local_filters.py#L72)
aplica [threshold](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/image_processing/operations/point.py#L81) y conserva los recuentos de blancos y cambios.
[footprint](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/image_processing/operations/morphology.py#L17) y [morphology](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/image_processing/operations/morphology.py#L62) usan OR y
AND sobre las posiciones activas de un cuadrado o cruz centrados. Cada pasada
extiende con ceros fuera de la imagen.

- **Dilatación y erosión.** [test_cross_dilates_point_and_erodes_without_testing_corners](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/tests/test_morphology.py#L28)
expande un punto a cinco blancos y vuelve a un punto. [test_inclusive_threshold_and_changes](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/tests/test_local_filters.py#L32)
incluye el nivel 128 en la máscara con T = 128.
- **Apertura y cierre.** [test_block_and_isolated_point](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/tests/test_filters_9d.py#L43)
contrasta las dos pasadas con máscaras explícitas. Un cuadrado de 3 × 3 deja
nueve blancos al abrir y once al cerrar. [test_closing_fills_hole_and_extends_intermediate_with_zero](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/tests/test_morphology.py#L58)
verifica el relleno del hueco y la pérdida del marco.
- **Borde exterior.** [test_signed_exterior_at_frame](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/tests/test_filters_9d.py#L60) comprueba
tres diferencias de −255. [test_binary_edge_and_chain](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/tests/test_local_filters_window.py#L65)
lee el signo y encadena la magnitud 255. [test_cropped_input_and_error](https://github.com/marting07/image-processing/blob/a527c7d99046760423fe390e2205dd59d17969eb/tests/test_local_filters_window.py#L103)
descarta resultados fallidos e impide promover el recorte central.
- **Límite.** Solo intervienen las posiciones activas. El cierre puede perder
blancos al tocar el marco. El visor trabaja con elementos de lado 1, 3, 5 o 7.

**Pendientes.** Ambos criterios de 9D quedan cubiertos. Sigue 9E, filtro de
membrana y fundamentos de probabilidad de 7.11. El flujo óptico continúa en pausa.

## Seguimiento 9E

[PR #31](https://github.com/marting07/image-processing/pull/31) · [Código y pruebas](https://github.com/marting07/image-processing/commit/6e6e8a004729818436dcda55866ed76127607f43) · 701 pruebas.
Se conserva el diagnóstico inicial. La [guía de laboratorio](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/docs/laboratorio-9e.md)
y la [derivación](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/docs/membrana-9e.md) explican las figuras 7.27–7.30
y el algoritmo 6. El [visor 2D](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/image_processing/app/membrane.py),
los [controles de señal y probabilidad](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/image_processing/app/membrane_examples.py)
y el recorrido [membrane_example](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/validation/reference.py#L571)
comparten el plano vigente. Se mantienen los criterios anteriores de Fourier y Wiener.

<a id="apartado-711"></a>
### 7.11 · Filtro de membrana (p. 167)

Pendiente → **Verificado**. [solve](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/image_processing/operations/membrane.py#L74) y
[_measure](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/image_processing/operations/membrane.py#L39) calculan U = D + λS. Para la cadena libre
de cuatro muestras con impulso inicial (figura 7.28), [test_gain_and_energy_at_both_weights](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_membrane_signal.py#L16)
da U de 1 a 0,380952 con λ = 1 y de 1000 a 0,749126 con λ = 1000.
Se compara cada par al mismo peso. En el control 2D de la guía,
[test_periodic_spatial_system](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_membrane.py#L11) da D = 776 y S = 124. Con λ = 1
la energía pasa de 6824 a 900. La caída del coste no mide por sí sola la
calidad visual.

<a id="apartado-7111"></a>
### 7.11.1 · Probabilidad de un evento (p. 167)

Pendiente → **Verificado**. [events](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/image_processing/operations/probability.py#L25)
y [test_figure_727_and_partition](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_probability.py#L12) reproducen la figura 7.27.
[Experimento 1](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/docs/probabilidad-9e.md#7111-eventos) con conteos 2, 2, 3 y 0. Las frecuencias suman uno, P(A) = 4/7,
P(B) = 5/7 y P(A ∩ B) = 2/7. [test_invalid_table](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_probability.py#L36) rechaza
una tabla sin observaciones.

<a id="apartado-7112"></a>
### 7.11.2 · Probabilidad condicional (p. 168)

Pendiente → **Verificado**. Con [events](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/image_processing/operations/probability.py#L25)
y la misma tabla, [Experimento 2](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/docs/probabilidad-9e.md#7112-condicionales) obtiene P(A | B) = 2/5 y P(B | A) = 1/2.
[test_null_condition_is_distinct_from_zero_probability](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_probability.py#L21)
verifica que con 0, 2, 0, 1 la primera queda indefinida y la segunda vale cero.

<a id="apartado-7113"></a>
### 7.11.3 · Independencia (p. 169)

Pendiente → **Verificado**. [events](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/image_processing/operations/probability.py#L25) comprueba
la factorización mediante productos enteros. [Experimento 3](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/docs/probabilidad-9e.md#7113-independencia) y
[test_independence_and_exact_counts](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_probability.py#L28) dan 18 = 18 con 2, 1, 4, 2,
frente a 14 ≠ 20 en la figura 7.27. La prueba incluye conteos grandes para
evitar falsas igualdades debidas al redondeo.

<a id="apartado-7114"></a>
### 7.11.4 · Regla de Bayes (p. 169)

Pendiente → **Verificado**. [bayes](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/image_processing/operations/probability.py#L54) normaliza
en escala logarítmica. [Experimento 4](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/docs/probabilidad-9e.md#7114-bayes) y
[test_reconstruct_conditional_and_three_hypotheses](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_probability.py#L47) recuperan
(0,5 y 0,5) para la partición de la figura 7.27 y (0,4, 0,6 y 0) para tres
hipótesis. Ambas distribuciones suman uno.
[test_undefined_posterior_and_invalid_probabilities](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_probability.py#L59) rechaza evidencia nula.

<a id="apartado-7115"></a>
### 7.11.5 · Estimador de máxima verosimilitud (p. 169)

Pendiente → **Verificado**. [log_likelihood](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/image_processing/operations/probability.py#L78)
y [gaussian_estimate](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/image_processing/operations/probability.py#L94) permiten verificar [Experimento 5](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/docs/probabilidad-9e.md#7115-ml-y-map).
[test_grid_maxima_match_ml_and_map](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_probability.py#L71) compara la solución
analítica y un barrido con paso 0,25 sobre (1, 2, 6). Con ambas varianzas
en 0,5 y media previa cero se obtiene ML = 3 y MAP = 2,25.
[test_events_and_gaussian_updates](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_membrane_window.py#L89) confirma el efecto
de cambiar la información previa. El ejercicio estima una media común.
En 7.43 hay un parámetro por posición y la penalización acopla vecinos.

<a id="apartado-7116"></a>
### 7.11.6 · Interpretación en frecuencia (p. 171)

Pendiente → **Verificado**. [signal_study](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/image_processing/operations/membrane_signal.py#L52)
distingue la cadena libre del anillo. Para λ = 1,
[test_edge_impulse_distinguishes_free_chain_from_ring](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_membrane_signal.py#L11)
da 1/21 y 3/15 en la última muestra. En Nyquist, las figuras 7.29 y 7.30
dan ganancias 1/5 y 1/4001 para λ = 1 y 1000. El algoritmo 6 reutiliza
[solve_spectrum](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/image_processing/operations/membrane.py#L85) en [study](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/image_processing/lab/membrane.py#L21).
[test_weight_sweep_and_cached_spectrum](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_membrane.py#L46) verifica DFT y FFT,
ganancia unitaria en continua y residuo espacial menor que 10⁻⁹ para λ = 0, 1
y 1000. [test_spatial_residual_detects_a_different_spectrum](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_membrane.py#L71)
detecta un espectro inconsistente con residuo máximo 0,5.
[test_two_levels](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_membrane_study.py#L13) confirma el centrado y la medida
antes de redondear. [test_signal_and_explicit_promotion](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_membrane_window.py#L68)
y [test_crop_cancel_and_failure](https://github.com/marting07/image-processing/blob/6e6e8a004729818436dcda55866ed76127607f43/tests/test_membrane_window.py#L111) verifican vigencia,
cancelación y encadenamiento.

**Límites y pendientes.** La solución 2D presupone borde periódico. Los extremos
libres se estudian en 1D. Las siete filas cumplen sus criterios. Sigue 10B,
revalidación del registro en 8.1. El flujo óptico continúa en pausa.

## Seguimiento 10B

[PR #34](https://github.com/marting07/image-processing/pull/34) · [Pruebas y guía](https://github.com/marting07/image-processing/commit/a73444680d8f5ff124c37c3838d04af4a1bd3282) · 709 pruebas.
Se conserva el diagnóstico inicial. La revisión corresponde a 8.1, página 175,
y reutiliza el estimador de la etapa 10 sin cambiar su código. La [práctica 10B](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/docs/laboratorio-10b.md)
incluye la derivación, los parámetros, el comando y las tablas completas.

<a id="apartado-81"></a>
### 8.1 · Registro (p. 175)

Con evidencia → **Verificado**. El [motor](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/image_processing/operations/registration.py) estima seis parámetros
con Gauss–Newton y Levenberg–Marquardt.

- **Jacobiano.** [_evaluate](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/image_processing/operations/registration.py#L74) acumula JᵀJ y Jᵀr.
[test_matches_finite_differences_of_residuals](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/tests/test_registration_10b.py#L29) los contrasta con diferencias
finitas del residuo a tolerancia relativa 10⁻⁸ fuera de la identidad.
[test_uses_central_derivatives_from_7d](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/tests/test_registration_10b.py#L87) obtiene los mismos valores con
Dx y Dy de 7D. [test_increment_is_measured_from_the_center](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/tests/test_registration_10b.py#L73) comprueba en
[_update](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/image_processing/operations/registration.py#L110) el paso al origen de la imagen. No había una prueba directa.
- **Error en esquinas.** [test_known_distances](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/tests/test_registration_10b.py#L106) contrasta
[estimate](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/image_processing/lab/registration.py#L46) con dos distancias
calculadas a mano, 5 y 6,1 px. [test_recovers_reference_to_moving](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/tests/test_registration.py#L38)
recupera una traslación y un movimiento combinado con ambos métodos.
- **Convergencia.** En [test_small_final_change_and_known_corners](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/tests/test_registration_10b.py#L120) el error
combinado baja de 4,243 a 0,01014 px y el último cambio es menor que 0,01 px.
[test_large_shift_stops_in_a_local_minimum](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/tests/test_registration_10b.py#L134) recupera Δx = 12 y registra
el mínimo local de Δx = 16, con 29,14 px en GN y 29,02 px en LM.
- **Falta de textura.** [test_insufficient_texture](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/tests/test_registration.py#L69) rechaza planos lisos y
rampas en un eje. [test_diagonal_stripes_have_one_direction](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/tests/test_registration_10b.py#L152) rechaza
franjas oblicuas. [test_noise_can_hide_the_missing_direction](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/tests/test_registration_10b.py#L163) muestra que
con ruido de σ = 1 el rango se completa, el RMSE es 1,31 y las esquinas quedan
a unos 25 px.
- **Lena.** En la copia local de 512 × 512 en gris, el ejemplo inicial del
diálogo pasa de 15,35 a 0,083 px con GN y 0,081 px con LM. Se recupera
Δx = 40. Con Δx = 80 ambos métodos fallan, con 119,1 y 128,4 px. El recorrido
[registration](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/validation/reference.py#L706) pasó con Lena y con Ondas RGB.

**Límites y pendientes.** El motivo «Cambio inferior a 0,01 píxeles» describe el
último paso y puede aparecer lejos de la solución, como en Δx = 80. El control
de rango no detecta una dirección sin textura cubierta por ruido. En pares
reales no hay error de esquinas que lo revele. El [contraste con las páginas 175 a 179](https://github.com/marting07/image-processing/blob/a73444680d8f5ff124c37c3838d04af4a1bd3282/docs/laboratorio-10b.md#contraste-con-las-páginas-175-a-179)
señala tres detalles de los apuntes, entre ellos el orden de c y r en las
derivadas y el signo de Levenberg–Marquardt. Continúa 11B, cámara. El flujo óptico continúa en pausa.

## Seguimiento 11B

[PR #33](https://github.com/marting07/image-processing/pull/33) · [Código y pruebas](https://github.com/marting07/image-processing/commit/5880e46593cc0986de83b20d138d8eee84f843d9) · 722 pruebas.
Primera de [cuatro entregas](camara-11b.md#entregas-de-11b). Cubre el modelo de cámara de 9.1 a 9.3 con
datos sintéticos y tolerancia de 10⁻⁹ px. La [guía](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/docs/camara-11b.md) contiene la derivación,
los parámetros y los comandos. No hay cambios en la interfaz.

<a id="apartado-91"></a>
### 9.1 · Modelo de cámara pinhole (p. 181)

Parcial → **Verificado**. [pinhole](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/image_processing/operations/camera.py#L82) sigue la
[derivación por triángulos semejantes](camara-11b.md#pinhole). [test_similar_triangles](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L36)
da (1, −0,5) mm para (500, −250, 3500) mm y f = 7 mm, y la mitad al doblar Z.
[test_null_depth_has_no_finite_image](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L43) deja sin imagen finita Z = 0.
[test_disparity_recovers_depth](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L55) proyecta con dos cámaras separadas 60 mm y obtiene
12 y 4 px a 3,5 y 10,5 m. [distance](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/image_processing/operations/depth.py) recupera ambas profundidades.

<a id="apartado-92"></a>
### 9.2 · Cámaras CCD (p. 183)

Pendiente → **Verificado**. [Sensor](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/image_processing/operations/camera.py#L21), [intrinsics](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/image_processing/operations/camera.py#L96) y [pixel_index](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/image_processing/operations/camera.py#L109) separan
tamaño físico, [matriz K y discretización](camara-11b.md#sensor-ccd). [test_physical_size_to_pixels](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L68)
pasa de 6,4 × 4,8 mm y 640 × 480 celdas a 0,01 mm por píxel y 700 px de focal.
[test_rectangular_pixels_skew_and_default_center](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L78) cubre píxeles no cuadrados y sesgo.
[test_discretization_and_limits](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L84) fija los bordes de celda y del sensor.
[test_quantization_error_is_half_a_pixel](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L91) mide 2,5 mm de error máximo a 3500 mm.

<a id="apartado-93"></a>
### 9.3 · Propiedades de la cámara proyectiva (p. 183)

Pendiente → **Verificado**. [compose](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/image_processing/operations/camera.py#L131) y [project](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/image_processing/operations/camera.py#L188) desarrollan las
[siete propiedades de la guía](camara-11b.md#cámara-proyectiva). [test_scale_invariance](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L117)
conserva píxel y profundidad con cinco escalas no nulas de P, de 10⁻²⁰⁰ a −10²⁰⁰, y tres del punto.
[test_vanishing_point](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L136) da (1020, 240) para la dirección (1, 0, 1) y diferencias
de 700, 350 y 1 px al acercarse. [test_image_at_infinity](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L145) trata direcciones
paralelas al sensor, el plano principal y el centro. [test_world_plane_is_a_homography](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L157)
enlaza con 5B y [test_depth_sign_separates_front_from_back](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L129) distingue el lado de la escena.

[test_columns_are_axis_vanishing_points_and_origin](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L165) y [test_first_rows_are_planes_through_the_image_axes](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L172)
comprueban las columnas y filas de P. [test_principal_point_of_calderon_matrix](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L193) aplica M m₃
a la matriz de la página 185 y obtiene (300,0001, 199,9999), como la K impresa en la 186.
[test_principal_point_and_forward_axis](https://github.com/marting07/image-processing/blob/5880e46593cc0986de83b20d138d8eee84f843d9/tests/test_camera.py#L179) conserva el sentido det(M) m₃ al cambiar el signo de P.

**Límites y pendientes.** Se cotejaron la notación, los signos y la figura 9.1 con las
páginas 181–184. La guía registra la errata de la segunda componente en la 182. El centro
como espacio nulo, citado en 9.3, se comprueba aquí por su imagen nula y se estima en 9.4.1. Los apartados 9.4–9.4.5 siguen pendientes y corresponden a
las entregas 2 y 3. El visor es la entrega 4. El flujo óptico continúa en pausa.

## Seguimiento 11B · Centro y RQ

[PR #35](https://github.com/marting07/image-processing/pull/35) · [Código y pruebas](https://github.com/marting07/image-processing/commit/b7ac44919a40b7421a51ade56a504f3360f5f2d1) · 736 pruebas.
Segunda de [cuatro entregas](camara-11b.md#entregas-de-11b). Se cotejó con las páginas 184–186. La
[guía](https://github.com/marting07/image-processing/blob/b7ac44919a40b7421a51ade56a504f3360f5f2d1/docs/camara-11b.md) contiene la derivación, los comandos y las erratas. Sin cambios en la interfaz.

<a id="apartado-941"></a>
### 9.4.1 · Centro de la cámara (p. 184)

Pendiente → **Verificado**. [camera_center](https://github.com/marting07/image-processing/blob/b7ac44919a40b7421a51ade56a504f3360f5f2d1/image_processing/operations/camera.py#L226) resuelve P C = 0 según la
[guía](camara-11b.md#centro-de-la-cámara). [test_center_projects_to_null_vector](https://github.com/marting07/image-processing/blob/b7ac44919a40b7421a51ade56a504f3360f5f2d1/tests/test_camera.py#L241) recupera (0, 0, 0)
y (1000, 0, 0) con error menor que 10⁻⁹ y comprueba que su imagen es nula.
[test_center_at_infinity_and_rank](https://github.com/marting07/image-processing/blob/b7ac44919a40b7421a51ade56a504f3360f5f2d1/tests/test_camera.py#L247) distingue la cámara afín y rechaza rango dos.

<a id="apartado-942"></a>
### 9.4.2 · Descomposición RQ (p. 184)

Pendiente → **Verificado**. [rq](https://github.com/marting07/image-processing/blob/b7ac44919a40b7421a51ade56a504f3360f5f2d1/image_processing/operations/camera.py#L253) y [decompose](https://github.com/marting07/image-processing/blob/b7ac44919a40b7421a51ade56a504f3360f5f2d1/image_processing/operations/camera.py#L281) siguen la
[tabla de giros](camara-11b.md#descomposición-rq). [test_rq_properties](https://github.com/marting07/image-processing/blob/b7ac44919a40b7421a51ade56a504f3360f5f2d1/tests/test_camera.py#L257) comprueba triangularidad exacta,
diagonal positiva, RRᵀ = I, det R = 1 y el producto a 10⁻¹². [test_rq_rejects_singular_and_reflection](https://github.com/marting07/image-processing/blob/b7ac44919a40b7421a51ade56a504f3360f5f2d1/tests/test_camera.py#L267)
rechaza casos sin factorización. [test_recovers_known_camera](https://github.com/marting07/image-processing/blob/b7ac44919a40b7421a51ade56a504f3360f5f2d1/tests/test_camera.py#L274) recupera K, R y C
con P escalada entre 10⁻²⁰⁰ y −10²⁰⁰, con error menor que 10⁻⁹.

<a id="apartado-943"></a>
### 9.4.3 · Ejemplo (p. 185)

Pendiente → **Verificado**. [test_calderon_example](https://github.com/marting07/image-processing/blob/b7ac44919a40b7421a51ade56a504f3360f5f2d1/tests/test_camera.py#L285) usa las cifras impresas de P.
Obtiene C = (1000,0007, 2000,0020, 1500,0003) y la K y la R de la página 186 con
tolerancias de 0,02, 0,002 y 0,0001. El residuo |K R − M| es menor que 10⁻¹⁰.
El [experimento](camara-11b.md#ejemplo-de-la-página-185) reproduce los valores.

**Límites y pendientes.** La RQ requiere una cámara finita. 9.4, 9.4.4 y 9.4.5 siguen
pendientes para la tercera entrega. El visor es la cuarta. El flujo óptico continúa en pausa.

## Seguimiento 11B · Estimación 3D–2D

[PR #36](https://github.com/marting07/image-processing/pull/36) · [Código y pruebas](https://github.com/marting07/image-processing/commit/7f945ee3415b7a145934daee2482299903082987) · 744 pruebas.
Tercera de [cuatro entregas](camara-11b.md#entregas-de-11b). Se cotejó con las páginas 186–188. La
[guía](https://github.com/marting07/image-processing/blob/7f945ee3415b7a145934daee2482299903082987/docs/camara-11b.md) contiene la derivación, los comandos y las erratas. Sin cambios en la interfaz.

<a id="apartado-94"></a>
### 9.4 · Calibración a partir de puntos correspondientes (p. 184)

Pendiente → **Verificado**. [estimate_camera](https://github.com/marting07/image-processing/blob/7f945ee3415b7a145934daee2482299903082987/image_processing/operations/camera_fit.py#L73) estima P y [decompose](https://github.com/marting07/image-processing/blob/7f945ee3415b7a145934daee2482299903082987/image_processing/operations/camera.py#L281)
separa K, R y C. [test_recovers_known_camera_from_six_points](https://github.com/marting07/image-processing/blob/7f945ee3415b7a145934daee2482299903082987/tests/test_camera_fit.py#L45) recupera P a 10⁻⁶ y predice cuatro puntos
reservados a 10⁻⁸ px. [test_noisy_overdetermined_fit_on_reserved_points](https://github.com/marting07/image-processing/blob/7f945ee3415b7a145934daee2482299903082987/tests/test_camera_fit.py#L55), con perturbaciones de 0,1 px,
mide menos de 0,5 px en puntos reservados. El [experimento](camara-11b.md#estimación-desde-puntos-3d2d) explica el recorrido.

<a id="apartado-944"></a>
### 9.4.4 · Cálculo del modelo con puntos 3D–2D (p. 186)

Pendiente → **Verificado**. [estimate_camera](https://github.com/marting07/image-processing/blob/7f945ee3415b7a145934daee2482299903082987/image_processing/operations/camera_fit.py#L73) construye el sistema normalizado.
[test_coplanar_scene_is_rejected_even_with_noise](https://github.com/marting07/image-processing/blob/7f945ee3415b7a145934daee2482299903082987/tests/test_camera_fit.py#L70) y [test_other_degeneracies](https://github.com/marting07/image-processing/blob/7f945ee3415b7a145934daee2482299903082987/tests/test_camera_fit.py#L77) rechazan planos,
rango insuficiente y repeticiones. [test_translation_and_units_do_not_change_prediction](https://github.com/marting07/image-processing/blob/7f945ee3415b7a145934daee2482299903082987/tests/test_camera_fit.py#L62) comprueba
la normalización con coordenadas desplazadas un millón de unidades.

<a id="apartado-945"></a>
### 9.4.5 · Ejemplo (p. 187)

Pendiente → **Verificado**. [test_calderon_example](https://github.com/marting07/image-processing/blob/7f945ee3415b7a145934daee2482299903082987/tests/test_camera_fit.py#L102) usa los ocho pares de la página 187. El RMSE es menor
que 10⁻⁶ px, C = (1000,0007, 2000,0020, 1500,0003) como en la página 188 y K, R y P coinciden con las
impresas. [test_calderon_reserved_corners](https://github.com/marting07/image-processing/blob/7f945ee3415b7a145934daee2482299903082987/tests/test_camera_fit.py#L126) ajusta con seis vértices y predice los otros dos a menos de 10⁻⁵ px.
Los puntos quedan detrás del plano principal, y la guía lo documenta.

**Límites y pendientes.** No hay ajuste no lineal ni distorsión de lente, que los apuntes no piden.
La escena debe ser no coplanar. Falta el visor, cuarta entrega de 11B. El flujo óptico continúa en pausa.

<a id="visor-11b"></a>
## Seguimiento 11B · Visor

[PR #37](https://github.com/marting07/image-processing/pull/37) · [Código y pruebas](https://github.com/marting07/image-processing/commit/1d0c9c575e9502c5b2aca3de1682eb5c4e33193a) · 750 pruebas.
Última de [cuatro entregas](camara-11b.md#entregas-de-11b). Las filas 9.1 a 9.4.5 conservan **Verificado** y ganan
una práctica en la interfaz. La [guía del visor](https://github.com/marting07/image-processing/blob/1d0c9c575e9502c5b2aca3de1682eb5c4e33193a/docs/camara-11b.md#visor) da los parámetros.

- **9.1–9.3.** [model_view](https://github.com/marting07/image-processing/blob/1d0c9c575e9502c5b2aca3de1682eb5c4e33193a/image_processing/lab/camera_study.py#L62) muestra K, P, punto principal, fugas, profundidad y
  disparidad. [test_model_links_focal_distance_and_disparity](https://github.com/marting07/image-processing/blob/1d0c9c575e9502c5b2aca3de1682eb5c4e33193a/tests/test_camera_window.py#L21) obtiene 12 px a 3,5 m y 6 px a 7 m.
- **9.4–9.4.5.** [calibrate](https://github.com/marting07/image-processing/blob/1d0c9c575e9502c5b2aca3de1682eb5c4e33193a/image_processing/lab/camera_study.py#L128) ajusta P sin los puntos reservados y separa C, K y R.
  [test_exact_and_noisy_scenes](https://github.com/marting07/image-processing/blob/1d0c9c575e9502c5b2aca3de1682eb5c4e33193a/tests/test_camera_window.py#L34) exige menos de 10⁻⁵ px en reserva sin ruido y menos de 2 px con 0,5 px de ruido.
  [test_reserve_limits_and_degenerate_scene](https://github.com/marting07/image-processing/blob/1d0c9c575e9502c5b2aca3de1682eb5c4e33193a/tests/test_camera_window.py#L48) rechaza el plano. [test_click_selects_point_and_amplify_keeps_fit](https://github.com/marting07/image-processing/blob/1d0c9c575e9502c5b2aca3de1682eb5c4e33193a/tests/test_camera_window.py#L93)
  comprueba la inspección de un punto.
- **Recorrido.** [camera](https://github.com/marting07/image-processing/blob/1d0c9c575e9502c5b2aca3de1682eb5c4e33193a/validation/reference.py#L762) repite ambas prácticas en la ventana real y reproduce el centro de 9.4.5.

**Límites y pendientes.** Las escenas son sintéticas o de los apuntes. No se cargan correspondencias
propias ni se calibran fotografías. La revisión visual se hizo sin pantalla de macOS. 11B queda completa.
El flujo óptico continúa en pausa hasta revisar la matriz según la hoja de ruta.
