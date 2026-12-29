# Itinerario de procesamiento de imágenes

La etapa 0 prepara la validación de matrices. La meta de v0.1.0 abarca las dos primeras unidades de Visión I e incorpora histogramas. Las prácticas y sus comprobaciones son propuestas del proyecto. Las horas corresponden a los programas académicos de la Facultad de Ingeniería Eléctrica de la UMSNH.

Las referencias por sección remiten a los [apuntes de Visión de Félix Calderón Solorio, 22 de noviembre de 2021](https://lc.fie.umich.mx/~calderon/vision/Notas/vision.pdf). Si el servidor docente no está disponible, consulta la [copia de Internet Archive del 10 de julio de 2025](https://web.archive.org/web/20250710153946id_/https://lc.fie.umich.mx/~calderon/vision/Notas/vision.pdf). El documento reúne métodos de varios temas en un solo volumen. Cada práctica deberá identificar la ecuación, sus supuestos, el cálculo manual y una prueba reproducible.

## Orden de trabajo

La [hoja de ruta](../ROADMAP.md) recoge la recuperación 1B–11B, ya cerrada, las etapas 12 y 13 de aplicaciones y la etapa 14, con la que empieza Visión II. La [matriz por apartado](trazabilidad-calderon.md) incluye los nueve capítulos de los apuntes. Las tablas de los cursos resumen las prácticas y conservan el orden académico.

## Visión Computacional I

El [programa IA7720-T](https://escolar.fie.umich.mx/20242024/coordacademia/programa.php?materia=IA7720-T&nombre_materia=Visi%C3%B3n%20Computacional%20I) distribuye 48 horas en seis unidades.

| Unidad | Práctica propuesta | Cómo comprobarla | Apuntes |
| --- | --- | --- | --- |
| 1. Representación y visualización · 4 h | Generar un patrón RGB, inspeccionar sus canales y calcular el gris por promedio. | El rojo puro da 85 y un tono neutro conserva su intensidad con cualquier zoom. | §§ 1.1 y 1.2.1 |
| 2. Operadores y geometría · 8 h | Explorar brillo, negativo, contraste lineal y sigmoide, umbral, ventanas e interpolación. Componer transformaciones afines y aplicar una homografía dada. | Comparar el histograma antes y después. Verificar una media local, la identidad y una traslación entera. | §§ 1.2 y 1.3 |
| 3. Convolución y correlación · 10 h | [Desarrollar las sumas discretas](convolucion.md) y ensayar un núcleo asimétrico sobre un impulso. | Comprobar la orientación del núcleo y comparar el cálculo directo con el separable cuando proceda. | Caps. 2–4 |
| 4. Fourier · 10 h | [Calcular la DFT y su inversa](fourier.md), visualizar magnitud y fase y construir una FFT. | Una constante solo tiene componente continua. Medir el error de reconstrucción y comparar ambas transformadas en tamaños compatibles. | Cap. 5 |
| 5. Filtrado · 8 h | [Aplicar filtros pasa bajas y pasa altas](filtrado.md) en los dominios espacial y frecuencial. | Un pasa altas ideal anula una constante con borde periódico. Comparar métodos con la misma extensión de borde. | Caps. 5 y 7 |
| 6. Aplicaciones · 8 h | [Estimar un registro afín](registro.md), [calcular disparidad y profundidad](estereoscopia.md), [estimar flujo óptico local](flujo-optico.md) y segmentar por [umbral](segmentacion.md) y por [semillas](crecimiento-regiones.md). | Crear pares desplazados y máscaras sintéticas para contrastar alineación, disparidad, movimiento y regiones. | § 8.1 para registro |

## Visión Computacional II

El [programa IA7721-T](https://escolar.fie.umich.mx/20242024/coordacademia/programa.php?materia=IA7721-T&nombre_materia=Visi%C3%B3n%20Computacional%20II) requiere Visión I. Sus cinco unidades suman 48 horas.

| Unidad | Práctica propuesta | Cómo comprobarla |
| --- | --- | --- |
| 1. Puntos y líneas · 9 h | Calcular derivadas, tensor de estructura y valores propios. [Detectar puntos](puntos.md), [bordes](bordes.md), [rectas](rectas.md) y [círculos](circulos.md) y aplicar la [transformada de Hough para rectas y círculos](#hough-en-la-primera-unidad). | Distinguir una zona uniforme, un borde y una esquina. Recuperar la posición y orientación de una recta, y el centro y radio de una circunferencia. |
| 2. Regularización · 9 h | [Resolver un mismo problema](regularizacion.md) por Gauss-Seidel, gradiente conjugado y Fourier cuando el modelo y los bordes lo permitan. [Reconstruir datos incompletos](incompletos.md) y [conservar los bordes](bordes-conservados.md), donde Fourier no se aplica. | Comparar residuos, convergencia y error de reconstrucción. |
| 3. Flujo óptico · 10 h | [Estudiar el método de Horn](flujo-horn.md) y su [extensión multiescala](flujo-multiescala.md). | Medir el error del desplazamiento en regiones con textura y sin oclusiones. |
| 4. Registro · 10 h | Alinear pares deformados mediante [modelos afines y proyectivos](registro-proyectivo.md) y [no paramétricos](registro-no-parametrico.md) y unir varias fotos en una [panorámica](panoramica.md). | Reservar puntos de control para medir el error después de la alineación. |
| 5. Segmentación · 10 h | Delimitar regiones mediante [histogramas](clases-histograma.md) y grafos con [corte mínimo](corte-minimo.md) y [unión de regiones](union-regiones.md). | Dividir el área de intersección con la máscara esperada entre el área de unión. |

La sección 7.11 aporta un ejemplo de regularización con membrana. Las secciones 1.3 y 8.1 y el [tutorial de registro paramétrico de Romero y Calderón](https://dep.fie.umich.mx/~calderon/personales/Articulos/2007_tutorial.pdf) apoyan el estudio del registro. La [guía de estereoscopía](estereoscopia.md#lecturas) reúne fuentes específicas para la geometría y la búsqueda por ventanas. La [guía de flujo local](flujo-optico.md) recoge las referencias de Lucas, Kanade y Bouguet. Queda por documentar la bibliografía adicional de Visión II.

El mapa log-polar, las homografías por correspondencias, las imágenes integrales, el muestreo, la transformada de coseno, las wavelets y la calibración forman parte de la recuperación previa a flujo óptico. El filtro de membrana se introduce en 9E antes del tratamiento general de regularización en Visión II.

### Hough en la primera unidad

El apartado 1.4 de IA7721-T trata la determinación de líneas. El laboratorio
usará la [transformada de Hough](https://homepages.inf.ed.ac.uk/rbf/HIPR2/hough.htm)
para ese tema y añadirá la detección de circunferencias como extensión de la
misma unidad. Las dos prácticas irán antes de regularización.

1. **[Preparar los bordes](bordes.md).** Calcular el gradiente, su magnitud y orientación.
   Obtener un mapa binario y comprobarlo primero con contornos conocidos.
2. **[Detectar rectas](rectas.md).** Para cada punto de borde (x, y), recorrer los ángulos
   de la normal en `[0°, 180°)` y votar en el acumulador de distancia con signo
   y ángulo mediante `ρ = x cos θ + y sin θ`. Identificar los máximos y
   suprimir detecciones duplicadas. Con cinco puntos en la columna x = 2,
   la celda de ρ = 2 y θ = 0° debe recibir cinco votos.
3. **[Detectar círculos](circulos.md).** Buscar centros (a, b) que satisfagan
   `(x − a)² + (y − b)² = r²`. Empezar con radio fijo y después recorrer
   un intervalo de radios, con un acumulador de centros por radio. En una
   imagen de 11 × 11, los puntos (2, 5), (8, 5), (5, 2) y (5, 8) deben
   respaldar el centro (5, 5) con radio 3.

La votación y la búsqueda de máximos se implementan a mano. En PyQt6 se comparan
la entrada, los bordes, el acumulador y las detecciones superpuestas. Al
seleccionar un máximo se resalta la figura correspondiente. Se comprueban también
contornos incompletos, ruido y una imagen sin bordes.

## Tercer plan del proyecto · Reconocimiento general y facial

Esta extensión independiente propone construir los métodos paso a paso a partir de los resultados de Visión I y II.

1. **[Reconocimiento general](figuras.md).** Segmentar figuras sintéticas, describirlas mediante área y proporciones, calcular distancias, asignar la clase más cercana y [rechazar las desconocidas](desconocidas.md). Evaluar con figuras reservadas y una matriz de confusión.
2. **[Reconocimiento facial](rostros.md).** Trabajar localmente con rostros sintéticos o muestras autorizadas. Alinear puntos de referencia, normalizar intensidad, extraer descriptores y comparar distancias manualmente. Fijar el umbral con ejemplos de validación y medir falsas aceptaciones y rechazos en pares distintos. Mantener las muestras personales fuera del repositorio. La [práctica con fotografías reales](fotos-reales.md) usa un corpus de voluntarios en una carpeta local. Una [red pequeña](red-rostros.md) aprende a comparar los rostros.
3. **Caracteres manuscritos y objetos.** Comparar [métodos estadísticos](digitos.md) con un [perceptrón multicapa](perceptron.md) y una [red convolucional pequeña](convolucional.md). Implementar a mano la propagación, la pérdida, los gradientes y la actualización de pesos. Verificar gradientes con diferencias finitas antes de entrenar.
4. **[Identificación facial](galeria.md).** Distinguir verificación de pares e identificación en una galería. Separar las sesiones de inscripción y consulta, y reservar personas ausentes de la galería para evaluar el rechazo de desconocidos. Usar muestras de voluntarios con consentimiento. Mantener las imágenes y sus derivados fuera de GitHub.

En cada experimento se separarán entrenamiento, validación y prueba antes de producir variaciones. Las versiones de una misma imagen permanecerán juntas.
