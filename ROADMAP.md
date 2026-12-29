# Hoja de ruta

La primera versión publicada, [v0.1.0](https://github.com/marting07/image-processing/releases/tag/v0.1.0), reúne las unidades 1 y 2 de Visión
Computacional I y añade histogramas. La [v0.2.0](https://github.com/marting07/image-processing/releases/tag/v0.2.0) completa Visión I y II y empieza el reconocimiento. Cada etapa tiene su propia solicitud
de cambios y se verifica sobre el último commit.

## Prioridad actual · Rostros

**La etapa 21 verifica e identifica rostros.** La [entrega 21A](docs/rostros.md#entregas-de-la-etapa) decide si dos rostros sintéticos son de la misma persona. La [21B](docs/galeria.md) busca a una persona en una galería y rechaza a quien no está inscrito. La [21C](docs/fotos-reales.md) verifica con fotografías de voluntarios leídas de una carpeta local, siempre fuera del repositorio. La [21D](docs/red-rostros.md) entrena una red pequeña que aprende a comparar rostros.

**La etapa 20 reconoce dígitos manuscritos.** La [entrega 20A](docs/digitos.md#entregas-de-la-etapa) usa centros y vecinos. La [20B](docs/perceptron.md) entrena un perceptrón multicapa con los gradientes escritos a mano. La [20C](docs/convolucional.md) añade una red convolucional pequeña que tolera desplazamientos. Con 20C terminó la etapa.

**La etapa 19 empieza el tercer plan**, con Visión I y II completas. La [entrega 19A](docs/figuras.md#entregas-de-la-etapa) describe cada figura con pocas medidas y le asigna la clase más cercana. La 19B rechaza las figuras que no se entrenaron.

**La etapa 15 desarrolló regularización.** Se dividió en [tres entregas](docs/regularizacion.md#entregas-de-la-etapa). La 15A compara métodos de solución, la 15B reconstruye datos incompletos y la 15C conserva los bordes. Con 15C terminó la unidad 2. **La etapa 16 desarrolló el flujo óptico denso** en [dos entregas](docs/flujo-horn.md#entregas-de-la-etapa). La 16A resuelve el método de Horn y la 16B, su extensión multiescala. Con 16B terminó la unidad 3. **La etapa 17 desarrolló el registro** en [tres entregas](docs/registro-proyectivo.md#entregas-de-la-etapa). La 17A compara los modelos afín y proyectivo con puntos de control, la 17B añade la deformación no paramétrica y la 17C aplica los dos registros a una panorámica. Con 17C terminó la unidad 4. **La etapa 18 desarrolló la segmentación por histogramas y grafos** en [tres entregas](docs/clases-histograma.md#entregas-de-la-etapa). La 18A reparte los niveles en varias clases, la 18B añade los vecinos con un corte mínimo y la 18C une regiones sobre un grafo. Con 18C terminan la unidad 5 y Visión II. Un [repaso con fotografías](docs/fotografias.md) añadió el encuadre de imágenes grandes.

**La etapa 14 desarrolló puntos y líneas.** Sus [cuatro entregas](docs/puntos.md#entregas-de-la-etapa) son puntos con el tensor de estructura (14A), bordes (14B), rectas (14C) y círculos (14D) con la transformada de Hough. Con 14D terminó la unidad 1 de Visión II. La [etapa 13](docs/segmentacion.md#entregas-de-la-etapa) completó la unidad 6 y con ella Visión I.

La [revisión completa de la matriz](docs/trazabilidad-calderon.md#revisión-completa-antes-de-la-etapa-12) verifica los capítulos 1–9 de los apuntes de Félix Calderón. La etapa 12, flujo óptico de Lucas–Kanade, se cerró en la [PR #16](https://github.com/marting07/image-processing/pull/16). Se mantienen las entregas 0–13. Los sufijos identifican prácticas complementarias, sin renumerar lo publicado.

La [matriz de trazabilidad](docs/trazabilidad-calderon.md) vincula cada apartado con evidencia en el repositorio, una etapa y una comprobación. La [práctica 1B](docs/representacion.md) verifica las ocho filas de representación. La [práctica 5B](docs/geometria-5b.md) verifica las seis filas de geometría. El [laboratorio 7B](docs/laboratorio-7b.md) verifica los 22 apartados de señales y sistemas. La [práctica 7C](docs/laboratorio-7c.md) verifica los doce apartados de correlación, convolución y respuesta a exponenciales. La [práctica 7D](docs/laboratorio-7d.md) verifica los tres apartados de suavizado y derivadas. La [práctica 7E](docs/laboratorio-7e.md) verifica las dos filas de imágenes integrales, incluido el ejemplo 4.7.1. La [práctica 8B](docs/laboratorio-8b.md) verifica los 39 apartados de Fourier de 5.1 a 5.8. La [práctica 8C](docs/laboratorio-8c.md) verifica los nueve apartados de muestreo de 5.9 a 5.10.5. La [práctica 8D](docs/laboratorio-8d.md) verifica los nueve apartados de coseno de 6.1 a 6.2.5. La [práctica 8E](docs/laboratorio-8e.md) verifica los seis apartados de wavelets de 6.3 a 6.3.5. La [práctica 9B](docs/laboratorio-9b.md) verifica los diez apartados de bandas y orientación de 7.1–7.5.1 y 7.7–7.8. La [práctica 9C](docs/laboratorio-9c.md) verifica el filtro de Wiener de 7.6. La [práctica 9D](docs/laboratorio-9d.md) verifica mediana y morfología de 7.9 y 7.10. La [práctica 9E](docs/laboratorio-9e.md) verifica los siete apartados de membrana y probabilidad de 7.11 a 7.11.6. La [práctica 10B](docs/laboratorio-10b.md) revalida el registro afín de 8.1. La [práctica 11B](docs/camara-11b.md) verifica los nueve apartados de cámara de 9.1 a 9.4.5. Cada bloque admite varias entregas pequeñas. Cuando un apartado ya tenga evidencia, reutilizarla y comprobarla antes de escribir más código.

| Orden | Etapa | Apartados | Entrega y comprobación de cierre |
| --- | --- | --- | --- |
| 1 | 1B · Representación | 1.1–1.2 | PPM P3, equivalencia del visor Java con PyQt6 y repaso de operadores. Leer un caso RGB de seis píxeles, inspeccionar las tripletas y rechazar entradas incompletas. |
| 2 | 5B · Geometría | 1.3 | Comparar mapeo directo e inverso, añadir log-polar y estimar homografías por puntos. Verificar reproyección sobre puntos reservados y detectar degeneraciones. Reutilizar el cálculo de espacio nulo en 11B. |
| 3 | 7B · Señales y sistemas | 2–3 | Visor de muestras 1D y perfiles de imagen. Periodicidad, paridad, causalidad, estabilidad e invariancia con pruebas y contraejemplos. |
| 4 | 7C · Correlación y convolución | 4.1–4.5, 4.8 | Sumas 1D y 2D, impulsos, propiedades, separabilidad y respuesta a exponenciales. Distinguir soporte completo, recorte y extensión periódica. |
| 5 | 7D · Suavizado y derivadas | 4.6 | Gaussiana espacial, diferencias y derivadas de gaussianas. Inspeccionar gradiente, magnitud y orientación sobre rampa, escalón y Lena. |
| 6 | 7E · Imágenes integrales | 4.7 | Construir y visualizar prefijos, comparar sumas de rectángulos con cálculo directo incluso en esquinas. |
| 7 | 8B · Fourier | 5.1–5.8 | Completar ejemplos, coste, pares e identidades. Probar cada propiedad con su convención y distinguir convolución circular de lineal con relleno. |
| 8 | 8C · Muestreo | 5.9–5.10 | Variar frecuencia y fase. Medir aliasing, efecto del prefiltro y error de reconstrucción sinc. |
| 9 | 8D · Coseno | 6.1–6.2 | DCT I–IV, inversas, separabilidad y compresión global y por bloques a igual presupuesto. Medir error y fracción de coeficientes conservados. |
| 10 | 8E · Wavelets | 6.3 | Análisis y síntesis 1D y 2D. Reconstruir todos los niveles y contrastar pérdidas con 8D a igual fracción retenida. |
| 11 | 9B · Bandas y orientación | 7.1–7.5, 7.7–7.8 | Verificar los filtros disponibles. Añadir sintonización, paso y rechazo de banda y Gabor. Medir ganancia en tonos conocidos. |
| 12 | 9C · Restauración | 7.6 | Degradación controlada y Wiener. Comparar errores y tratar frecuencias con respuesta nula. |
| 13 | 9D · Mediana y morfología | 7.9–7.10 | Ruido impulsivo, mediana, dilatación, erosión, apertura y cierre. Verificar una ventana ordenada y máscaras pequeñas. |
| 14 | 9E · Membrana | 7.11 | Probabilidad, Bayes, máxima verosimilitud y regularización. Contrastar la solución espectral con la ecuación espacial. |
| 15 | 10B · Registro | 8.1 | Revalidar el registro existente con las derivadas estudiadas. Revisar Jacobiano, error en esquinas, convergencia y falta de textura. |
| 16 | 11B · Cámara | 9.1–9.4 | Pinhole, CCD, cámara proyectiva, centro, RQ y estimación 3D–2D. Reproyectar puntos reservados y enlazar focal y disparidad con profundidad. Se divide en [cuatro entregas](docs/camara-11b.md#entregas-de-11b). |

### Cómo decidir cuándo retomar la etapa 12

Estos criterios se cumplieron en la revisión citada. Se conservan como referencia para bloques futuros.

1. Revisar cada fila de la matriz, incluidos los ejemplos. Para teoría, aportar derivación, supuestos y comprobación o contraejemplo. Para métodos, aportar cálculo manual, prueba automatizada y práctica reproducible. Una misma práctica puede cubrir varias filas.
2. Usar NumPy básico para almacenamiento e índices y PyQt6 para la interfaz. Mantener los cálculos fuera de Qt. Registrar convención de ejes, bordes, normalización, precisión y tolerancias antes de evaluar. Mostrar el valor previo a la cuantización cuando corresponda.
3. Usar casos sintéticos deterministas en las pruebas y Lena local como referencia visual donde tenga sentido. Mantener la entrada original, el modo independiente y el encadenamiento explícito. Evitar incorporar imágenes privadas al repositorio.
4. Verificar en la revisión candidata que cada fila tenga evidencia enlazada y resultado registrado, incluidas las adaptaciones. Resolver los pendientes y parciales. Ejecutar la suite y revisar el estado de CI. Documentar la revisión usada antes de reanudar flujo.

Con Lucas–Kanade y la segmentación termina Visión I. En Visión II se conservan tensor de estructura, puntos y Hough para rectas y círculos antes de regularización, seguidos de flujo de Horn y multiescala, registro y segmentación avanzada. El reconocimiento general y facial sigue en el tercer plan. El laplaciano de gaussiana (LoG) se estudia en 4.6.2. Sobel, Prewitt, Roberts y Canny son extensiones didácticas posibles de 7D y Visión II, sin atribuirles apartados propios en este índice.

## Historial de entregas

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

La [etapa 13](docs/segmentacion.md) separa objetos por intensidad. En 13A se
comprueban el umbral de Otsu, la conectividad, el área mínima y la
intersección sobre unión con una máscara conocida. En
[13B](docs/crecimiento-regiones.md) las regiones crecen desde semillas y se
contrastan tres criterios de semejanza con luz desigual. El [temario](docs/temario.md)
detalla los cursos y la ruta de reconocimiento posterior.

## Inicio de Visión Computacional II

La [etapa 14A](docs/puntos.md) detecta puntos con el tensor de estructura. Se
comprueban los valores propios, las catorce esquinas de una escena conocida y
el efecto del ruido y de la escala sobre su posición.

La [etapa 14B](docs/bordes.md) obtiene bordes de un píxel con supresión de no
máximos e histéresis. Se comprueban la cobertura de contornos conocidos, los
píxeles sobrantes y la distancia al contorno.

La [etapa 14C](docs/rectas.md) vota por rectas desde esos bordes con la
[transformada de Hough](docs/temario.md#hough-en-la-primera-unidad). Se comprueban
los lados recuperados, los sobrantes y el error de ángulo y distancia.

La [etapa 14D](docs/circulos.md) vota por centros, primero con radio fijo y después
con radio variable. Se comprueban los centros, los radios y los arcos incompletos.
Con ella termina la primera unidad.

La [etapa 15A](docs/regularizacion.md) empieza la segunda unidad. Resuelve la membrana
de 9E con Gauss–Seidel, gradiente conjugado y Fourier. Se comprueban el residuo, las
iteraciones necesarias, la distancia entre soluciones y el error de reconstrucción.

La [etapa 15B](docs/incompletos.md) reconstruye píxeles perdidos, un caso que Fourier no
resuelve. Se comprueba el error en ellos frente a rellenarlos con la media.

La [etapa 15C](docs/bordes-conservados.md) debilita la suavidad en los saltos. Se comprueba
que la energía no aumente y que baje el error junto a los contornos.

La [etapa 16A](docs/flujo-horn.md) calcula el flujo denso de Horn. Se comprueba el error frente
al movimiento conocido, también donde no hay textura.

La [etapa 16B](docs/flujo-multiescala.md) añade una pirámide. Se comprueba que recupere un
desplazamiento que un solo nivel no alcanza.

La [etapa 17A](docs/registro-proyectivo.md) ajusta traslación, modelo afín y homografía. Se
comprueba el error en puntos de control reservados. Con movimientos grandes puede partir de
parejas de puntos.

La [etapa 17B](docs/registro-no-parametrico.md) estima un desplazamiento por píxel. Se comprueba
que recupere una deformación conocida sin plegarse.

La [etapa 17C](docs/panoramica.md) une varias fotos en una panorámica. Se comprueba el error de los
dos registros en puntos de control y el rechazo de parejas falsas.

La [etapa 18A](docs/clases-histograma.md) separa varias clases desde el histograma. Se comprueba el
IoU de cada método frente al límite que dan los parámetros verdaderos.

La [etapa 18B](docs/corte-minimo.md) corrige las clases con los vecinos. Se comprueba el corte contra
todas las particiones de grafos pequeños y su energía contra la de ICM.

La [etapa 18C](docs/union-regiones.md) une regiones vecinas y compara todos los métodos. Se comprueba
que recupere las siete regiones de la escena y que no quede ninguna unión pendiente.

La [etapa 19A](docs/figuras.md) reconoce figuras por la clase más cercana. Se comprueba el acierto en
figuras reservadas con una matriz de confusión.

La [etapa 19B](docs/desconocidas.md) rechaza figuras que no se entrenaron. Se comprueban las conocidas
rechazadas y las desconocidas aceptadas.

La [etapa 20A](docs/digitos.md) reconoce dígitos manuscritos reales. Se comprueba el acierto con personas que
no participaron en el entrenamiento.

La [etapa 20B](docs/perceptron.md) entrena un perceptrón multicapa con esos dígitos. Se comprueban los
gradientes con diferencias finitas.

La [etapa 20C](docs/convolucional.md) reconoce los dígitos con una red convolucional. Se comprueba que mover la
prueba una columna no cambia el acierto.

La [etapa 21A](docs/rostros.md) verifica parejas de rostros sintéticos. Se comprueban las falsas aceptaciones y los
falsos rechazos con personas que no fijaron el umbral.

La [etapa 21B](docs/galeria.md) identifica rostros sintéticos en una galería. Se comprueban los nombres correctos y las
personas ausentes aceptadas.

La [etapa 21C](docs/fotos-reales.md) verifica parejas de fotografías reales. Se comprueba que mover cada foto por
separado solo empeora el resultado sin alinear.

La [etapa 21D](docs/red-rostros.md) entrena una red siamesa para comparar rostros. Se comprueban los gradientes con
diferencias finitas y que rechace menos parejas correctas que el recorte completo.
