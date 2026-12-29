# Arquitectura del laboratorio

## Contrato de la etapa 0

La única función pública de esta etapa es `image_processing.core.image.validate_image(image) -> None`. Comprueba que la entrada sea un arreglo NumPy de tipo `uint8` con alto y ancho positivos y una de estas dos formas.

| Forma | Interpretación |
| --- | --- |
| `(alto, ancho)` | Un valor de gris por píxel |
| `(alto, ancho, 3)` | Canales rojo, verde y azul en ese orden |

Una entrada válida devuelve `None`. Una matriz gris de 1 × 1 es válida. Se rechazan, por ejemplo, una matriz vacía, una imagen de cuatro canales y una matriz de números flotantes. La validación comprueba la estructura. El orden real de los canales depende de quien proporciona la matriz.

## Etapa 1 · Del archivo al píxel

La [ventana](../image_processing/app/window.py) muestra una sesión en memoria.
[Session](../image_processing/lab/session.py) conserva el original de solo
lectura, la vista y las coordenadas. Los cambios de canal vuelven a tomar los
valores del original.

En **Comparar RGB**, el proceso de cálculo extrae tres planos independientes
y los vuelve a reunir con `compose_rgb`. La sesión conserva esa reconstrucción.
El [adaptador de imagen](../image_processing/adapters/images.py) interpreta la
muestra de un canal como intensidad o como índice de una paleta de 256 colores.
El selector actúa solo sobre la representación. Los cuatro visores comparten
coordenadas y propagan los cambios de zoom y desplazamiento una sola vez.

El [ejecutor](../image_processing/app/worker.py) usa un único proceso iniciado
con `spawn`. Asocia una devolución de llamada a la tarea en curso. Una solicitud
posterior retira esa devolución y reemplaza cualquier solicitud pendiente.
Un temporizador entrega los resultados al hilo de Qt. El promedio de gris
consulta una señal de cancelación al empezar cada fila. La lectura y los
patrones pueden terminar en segundo plano, pero se descartan si caducaron.

El [lector](../image_processing/adapters/images.py) valida la cabecera y
las dimensiones antes de decodificar. Solo la transferencia al visor y la
entrada de archivos usan QImage. El cálculo de color es independiente de Qt.
El límite de 16 millones de píxeles equivale a 48 MB de muestras RGB por
matriz. Entre procesos y vistas pueden coexistir varias copias. Hay que
medir el consumo antes de elevar ese límite.

## Etapa 1B · Representación de imágenes

El adaptador de archivos selecciona el [lector PPM P3](../image_processing/adapters/ppm.py)
por firma. Un flujo binario entrega bloques de hasta 64 KiB al analizador
ASCII. Se comprueba la cancelación antes de cada lectura. Se validan las
dimensiones y el máximo antes de reservar la matriz. El lector requiere
exactamente tres muestras por píxel y consume hasta el final para detectar
datos sobrantes. Las rutas de apertura principal, Registro y Estéreo
comparten el lector y el límite de 16 millones de píxeles.

El [modelo de la muestra](../image_processing/lab/representation.py) toma
hasta seis tripletas del original RGB y conserva sus coordenadas, una copia
de solo lectura y el texto canónico. El [diálogo](../image_processing/app/representation.py)
edita otra copia pequeña. Solo **Copiar P3** escribe en el portapapeles.
La selección, las ediciones y el zoom del diálogo son locales. En el hilo
gráfico solo se interpreta el ejemplo fijo de seis píxeles. Los archivos
externos se leen en el proceso hijo. La [práctica](representacion.md)
describe el redondeo, el formato y la equivalencia del visor.

## Etapa 2 · Experimentos

El [panel](../image_processing/app/experiment.py) crea un [experimento](../image_processing/lab/experiment.py)
al entrar por primera vez. El modelo conserva una copia de solo lectura de la
imagen original y empieza con esa misma matriz como entrada. El visor de
canales y el experimento comparten la fuente y el ejecutor. Volver al visor
cancela el trabajo pendiente y mantiene los pasos confirmados.

El panel espera 100 ms desde el último cambio antes de pedir una vista previa
con un máximo de 640 muestras por lado. **Aplicar** omite la espera y procesa
la entrada completa. Ambas rutas usan las mismas [operaciones puntuales](../image_processing/operations/point.py)
y la misma aritmética descrita en la [práctica](experimentos.md). El proceso
consulta la cancelación al comenzar cada fila y cada bloque de 16 384 píxeles.

El hilo de Qt asigna un identificador único a cada solicitud. El modelo acepta
una respuesta una sola vez, comprueba su forma y conserva la última salida
completa con su etiqueta. Cambiar parámetros invalida la promoción hasta el
siguiente cálculo completo. Una carga fallida mantiene la cadena anterior.

## Etapa 3 · Intensidad

El mismo modelo registra el intervalo y el ajuste de cada operación.
El cambio a gris es la única transformación que convierte una entrada RGB
en una matriz bidimensional. Solo al promoverla cambia la forma de la entrada.
Restablecer recupera el original en color y los ajustes de inicio.

Cuando se muestran las gráficas, el ejecutor calcula los [histogramas](../image_processing/operations/histogram.py)
de la pareja visible después de recibir la transformación. Un ajuste nuevo
retira el conteo anterior. Sin salida se cuenta la entrada una sola vez.
La [vista](../image_processing/app/histogram.py) dibuja las frecuencias con
Qt y sincroniza la inspección de niveles. Cambiar la escala o el canal no
requiere volver a recorrer la imagen. La [práctica](intensidad.md) detalla
los parámetros, el muestreo y los casos numéricos.

El arranque da prioridad a la ruta indicada por el usuario y después a la
muestra local de Lena. El lector aplica las mismas comprobaciones a ambas.
Si la muestra está ausente se genera un patrón sin acceder a la red.

## Etapa 4 · Vecindades

El [motor](../image_processing/operations/neighborhood.py) aprovecha que la
matriz de pesos es separable. Primero suma en horizontal y luego en vertical.
Conserva las sumas enteras de las filas necesarias en franjas de hasta 512
centros. Consulta la cancelación al comenzar cada franja y cada fila de
salida. Normaliza y redondea al final para evitar pérdida de precisión.

En la vista previa, el ejecutor recibe la entrada completa y el paso entre
centros. Reducir la entrada antes de filtrar cambiaría el significado de
la vecindad. El histograma de la vista previa cuenta los mismos centros
que los dos paneles. Cambiar el filtro, el tamaño o el borde invalida la
promoción y descarta las respuestas pendientes.

El [desglose](../image_processing/operations/detail.py) recorre directamente
una única ventana bidimensional sobre la entrada activa. Comparte la regla de
borde y los coeficientes con el motor. El [diálogo](../image_processing/app/neighborhood.py)
permite comprobar el resultado por canal. La [práctica](vecindades.md)
explica los tres bordes y los casos de control.

## Etapa 5 · Geometría

El [álgebra de matrices](../image_processing/operations/matrix.py) se implementa
con escalares. La inversa usa la adjunta y el determinante. Se ajusta la escala
con una potencia de dos y se rechaza la matriz si el valor absoluto del
determinante no supera 10⁻¹² veces la suma de las magnitudes de sus seis términos.
La proyección comprueba el divisor homogéneo con una tolerancia relativa de
10⁻¹² respecto al mayor término de esa coordenada.

El [remuestreo](../image_processing/operations/geometry.py) comparte un recorrido
inverso para transformaciones afines y proyectivas. Usa el lienzo original y
comprueba la cancelación al inicio de cada fila y cada 512 destinos. La vista
previa evalúa un subconjunto de ese mismo lienzo. El [estado geométrico](../image_processing/lab/geometry.py)
guarda matrices inmutables y el interpolador. La ventana conserva el mapa
asociado al resultado visible al cancelar o reemplazar una solicitud.

El [editor](../image_processing/app/matrix_editor.py) valida la matriz antes
de entregarla al experimento. El [inspector](../image_processing/app/geometry.py)
reutiliza los vecinos y pesos del motor. La [práctica](geometria.md) especifica
el centro, los ejes, el borde y la cuantización.

## Etapa 5B · Comparación y estimación geométrica

El [diálogo](../image_processing/app/mapping_dialog.py) delega el cálculo al
proceso de trabajo. [Las prácticas](../image_processing/lab/mappings.py)
separan el conteo de llegadas de los colores, comparan la vuelta log-polar
con la entrada y separan los pares de ajuste y reserva antes de estimar H.
El [cálculo de espacio nulo](../image_processing/operations/nullspace.py)
opera sobre matrices rectangulares con escalares y queda disponible para 11B.
El visor y el motor comparten coordenadas e interpolación. Los cambios de
parámetros descartan resultados anteriores del diálogo. Solo una acción
explícita transfiere la matriz o una imagen completa al experimento.
Véanse las [convenciones y controles](geometria-5b.md).

## Etapa 6 · Validación

Los [controles de validación](validacion.md) utilizan la misma ventana y el
mismo proceso que el laboratorio. Solo se invocan desde pruebas y comandos
independientes. La aplicación no depende de `validation/`. El inspector y
el motor comparten la [regla de desempate](geometria.md#empates-con-escalas-decimales).

## Etapa 7 · Convolución y correlación

El [núcleo inmutable](../image_processing/operations/convolution.py) conserva
los pesos escritos por el usuario. Al iniciar el cálculo se determina la
orientación efectiva. El recorrido directo reutiliza los índices de borde
en franjas de hasta 512 columnas y comprueba la cancelación por franja y fila.
El desglose reconstruye una sola ventana, incluidos los pesos cero que
se omiten en el recorrido completo. Ambos usan la misma cuantización.

El experimento conserva el método, el núcleo y el borde. Un cambio invalida
la promoción y las respuestas pendientes. El [editor](../image_processing/app/kernel_editor.py)
trabaja sobre una copia de los valores hasta aceptar. La [práctica](convolucion.md)
explica el signo de la suma, el desplazamiento y la saturación.

## Etapa 7B · Señales y sistemas

El [perfil](../image_processing/operations/profile.py) lee un intervalo de
una fila o columna y reutiliza la conversión a gris. Los motores de
[señales](../image_processing/operations/signals.py) y
[sistemas](../image_processing/operations/systems.py) operan con escalares
y secuencias sin Qt. Los periodos racionales usan fracciones exactas.

Las [prácticas](../image_processing/lab/signal_study.py) preparan ejes y
trazas. El [diálogo](../image_processing/app/signals_dialog.py) sincroniza
las dos gráficas y el píxel seleccionado sin alterar la sesión ni usar el
proceso de cálculo de imágenes. Los recorridos interactivos están acotados
a 2049 píxeles, 3201 posiciones de curva o 64 entradas para los ejemplos
de sistemas. La [guía](laboratorio-7b.md) define bordes, unidades y límites.

## Etapa 7C · Sumas y respuesta a exponenciales

Las [sumas 1D](../image_processing/operations/sequence_filter.py) y la
inspección comparten el mismo recorrido por pesos. Un término distingue
índice solicitado, fuente efectiva, muestra, peso y producto. La
[respuesta a exponenciales](../image_processing/operations/exponential_response.py)
contrasta la suma con una predicción independiente. Estas operaciones
aceptan secuencias sin Qt y conservan el signo y las componentes complejas.

El [estudio](../image_processing/lab/sequence_study.py) separa el índice
de salida de la posición de almacenamiento. El [diálogo](../image_processing/app/sequence_dialog.py)
lee el perfil de entrada de 7B y comparte el visor de gráficas. Usa hasta
cinco pesos para recorrer el tramo de la imagen. Las exponenciales causales
emplean 16 muestras y las periódicas 32. El inspector 2D sigue obteniendo
los nueve términos de la etapa 7. Los [casos de control](laboratorio-7c.md)
contrastan los resultados antes de cuantizar.

## Etapa 7D · Suavizado y derivadas

Los [núcleos 1D](../image_processing/operations/spatial_kernels.py)
alimentan el [motor separable](../image_processing/operations/spatial_derivatives.py).
Este reutiliza la extensión de borde de vecindades y conserva las pasadas
en doble precisión. El [laboratorio](../image_processing/lab/spatial_study.py)
prepara el gris, la rampa o el escalón y separa planos numéricos y vistas.
Los mapas se calculan en el proceso hijo con cancelación por fila.

El [diálogo](../image_processing/app/spatial.py) conserva la última selección
al cambiar de mapas. Cambiar un parámetro de cálculo invalida los resultados.
La [gráfica de pesos](../image_processing/app/spatial_detail.py) usa el
visor de 7B sin recalcular la imagen. Solo el suavizado completo y vigente
puede pasar a Experimentos mediante una acción explícita. La
[práctica 7D](laboratorio-7d.md) detalla los límites y las escalas.

## Etapa 7E · Imágenes integrales

El [motor](../image_processing/operations/integral.py) construye una
tabla de prefijos con margen de ceros y calcula la convolución rectangular
en dos recorridos de coste lineal en el número de píxeles. La
[práctica](../image_processing/lab/integral_study.py) separa los enteros
de 64 bits de sus vistas. El proceso hijo ejecuta los recorridos completos
y permite cancelar por fila.

El [diálogo](../image_processing/app/integral.py) reutiliza esa tabla al
mover la caja o marcar dos esquinas. Solo compara directamente la región
elegida, acotada a 512 × 512. Los [lienzos](../image_processing/app/integral_canvas.py)
superponen la selección y los prefijos sin modificar la matriz. La
[guía](laboratorio-7e.md) define los límites inclusivos, el área válida
y el encadenamiento explícito de la media de caja.

## Etapa 8 · Fourier

El [motor](../image_processing/operations/fourier.py) recibe un plano
`uint8` o `complex128` y produce una matriz `complex128` independiente.
Calcula cada eje con aritmética escalar de Python. Las [vistas](../image_processing/operations/spectrum.py)
cuantizan magnitud y fase en matrices separadas. La inversa siempre recibe
los coeficientes complejos originales.

El [análisis](../image_processing/lab/fourier.py) selecciona el plano y
mide tiempos y errores. El [diálogo](../image_processing/app/fourier.py)
reutiliza el proceso de cálculo del laboratorio. Solo se envía la región
seleccionada, de hasta 512 × 512. Cambiar el método, plano o región cancela
el trabajo y descarta respuestas tardías. Centrar o cambiar la escala
reutiliza los coeficientes. Al volver se conserva la entrada activa y el
último resultado completo. Los datos espectrales no se promueven como
imágenes de 8 bits.

## Etapa 8B · Experimentos de Fourier

La [práctica](laboratorio-8b.md) reutiliza la DFT de una fila y el mismo
motor radix 2. La traza opcional conserva la permutación y la salida de
cada etapa solo al solicitar las mariposas. El [laboratorio](../image_processing/lab/fourier_study.py)
prepara muestras, predicciones y errores complejos sin depender de Qt.

El [visor](../image_processing/app/fourier_study.py) usa el canal, la región
y el píxel del análisis vigente. Las series locales tienen hasta 128
muestras. Los cálculos 2D usan el proceso de trabajo compartido y reciben
un recorte de hasta 16 × 16 o generan un ejemplo sintético de hasta 128 × 128.
Al cambiar de caso o cerrar se descarta la respuesta anterior. Los errores
se muestran en la práctica. Ninguna vista 8B se promueve al experimento.

## Etapa 8C · Muestreo y aliasing

El [visor](../image_processing/app/sampling.py) comparte el ciclo de vida
del explorador 8B y recibe el plano vigente. El [laboratorio](../image_processing/lab/sampling_study.py)
prepara las gráficas y recorta antes de enviar al proceso compartido.
Se admiten cuadrados de 16 a 512 por lado en potencias de dos. Cambiar de
parámetros descarta respuestas anteriores. Las FFT y el prefiltro 2D
consultan la cancelación. Solo se cuantizan los mapas para mostrar.

El [motor 2D](../image_processing/operations/decimation.py) usa un corte
estricto por eje y compara ambas rutas sobre posiciones idénticas. Las
[series 1D](../image_processing/operations/sampling.py) utilizan el mismo
criterio. Las [réplicas](../image_processing/operations/replicas.py) y la
[sinc](../image_processing/operations/sinc.py) separan la referencia
continua de sus muestras. La [guía](laboratorio-8c.md) detalla los límites,
las escalas y la diferencia entre cambio de intensidad y error de interpolación.

## Etapa 8D · Transformada discreta del coseno

El [motor 1D](../image_processing/operations/dct.py) guarda hasta ocho bases
inmutables por tamaño y tipo en una caché compartida. El [motor 2D](../image_processing/operations/dct_planes.py)
aplica las sumas por eje y reutiliza la FFT manual para longitudes potencia
de dos desde 16. La suma doble independiente se limita a 16 muestras por eje.

El [diálogo](../image_processing/app/cosine.py) recibe un único plano
de Fourier. El proceso de cálculo prepara una copia y dos espectros en
doble precisión. El diálogo los conserva hasta cerrar. Al cambiar el
porcentaje, [compresión](../image_processing/operations/dct_compression.py)
vuelve a calcular máscaras, inversas y métricas. El [laboratorio](../image_processing/lab/dct_study.py)
convierte las salidas a mapas visibles. Las vistas comparten las coordenadas
y el zoom. Cambiar de tema o cerrar descarta las respuestas pendientes.

Los [ejemplos pequeños](../image_processing/lab/cosine_examples.py) se
resuelven en memoria con hasta 64 muestras por perfil. Solo una reconstrucción
vigente de tamaño completo puede pasar de Fourier a la entrada de Experimentos
por acción explícita. Véase la [práctica](laboratorio-8d.md).

## Etapa 8E · Wavelets de Haar

El [análisis 1D](../image_processing/operations/wavelet.py) conserva
las filas intermedias de semisuma y semidiferencia para los cuadros 6.5
y 6.6. El [motor 2D](../image_processing/operations/wavelet_planes.py)
usa la base ortonormal y recorre solo la aproximación en cada nivel.
Requiere divisiones exactas por dos y admite hasta nueve niveles en 512 × 512.

La [práctica](laboratorio-8e.md) de compresión limita los controles a
los tres niveles de la figura 6.20. Comparte con 8D la [extensión,
máscara y medición](../image_processing/operations/compression.py) y la
[conversión a mapas visibles](../image_processing/lab/compression.py).
La DCT recibe un número entero de posiciones por bloque. Sus espectros
se calculan al entrar en la comparación y se reutilizan en el diálogo.

El [visor](../image_processing/app/wavelets.py) ejecuta las transformaciones
de imagen en el proceso de cálculo. Al cambiar parámetros descarta el
resultado anterior y deshabilita el encadenamiento. El ejemplo de ocho
muestras es independiente del plano y se actualiza en el hilo de la interfaz.

## Etapa 9 · Filtrado

El [diálogo de filtrado](../image_processing/app/filtering.py) toma del
análisis vigente el plano, la transformada y el método de inversión.
El [laboratorio](../image_processing/lab/filtering.py) combina dos cálculos
independientes, la convolución periódica en doble precisión y el producto
complejo por una respuesta real. Solo la media y el binomial tienen
referencia espacial. El [inspector](../image_processing/app/filter_detail.py)
usa los valores sin cuantizar para mostrar el aporte de una frecuencia.

El proceso hijo calcula las salidas y las vistas de 8 bits. Cambiar
parámetros, cancelar o volver descarta la tarea. Al promover la vista de
una imagen completa, la sesión guarda una copia inmutable en gris y
descarta el resultado previo. El original sigue disponible. Un recorte
solo admite inspección. La [práctica](filtrado.md) define las escalas y
la extensión periódica.

## Etapa 9B · Bandas y orientación

El [visor](../image_processing/app/orientation.py) parte del análisis vigente
de Fourier. La [práctica de imagen](../image_processing/lab/orientation.py)
proyecta frecuencia y dirección en los ejes. Para paso y rechazo, aplica
una máscara real par al espectro existente, invierte y resta en doble
precisión. Para Gabor usa convolución circular compleja separable sobre el
plano de entrada. La suma doble sirve como referencia en casos pequeños.

Los mapas se calculan fuera de la interfaz con cancelación. Las ganancias
usan índices espectrales. Los demás paneles comparten selección espacial.
Solo la salida de rechazo completa y vigente se puede encadenar de forma
explícita. Los [ejemplos de señales](../image_processing/lab/band_signals.py)
son independientes del estado de la sesión y tienen hasta 128 muestras.
La [guía](laboratorio-9b.md) describe las unidades y la cuantización.

## Etapa 9C · Restauración con Wiener

La [práctica 9C](laboratorio-9c.md) reutiliza el plano y el método de Fourier.
En modo comparación se usa la FFT. El motor de degradación reutiliza el filtro
espacial periódico y su respuesta con signo. El de Wiener calcula la ganancia
compleja, la estimación y el recuento de denominadores protegidos sin depender
de la imagen original. Ambos admiten cancelación.

`lab/restoration.py` separa la preparación de la observación y su espectro
de cada restauración. El diálogo descarta la observación al cambiar núcleo,
tamaño, ruido o semilla. Al variar β, γ o el operador, conserva la observación
y solicita solo la restauración al proceso de cálculo. El cambio de vista
reutiliza el resultado. Los paneles comparten selección y zoom, con coordenadas
independientes para espacio y frecuencia. La promoción requiere un resultado
vigente del plano completo en la vista de restauración de Experimentos.

## Etapa 9D · Mediana y morfología

La [práctica 9D](laboratorio-9d.md) tiene dos motores independientes del visor.
`operations/median.py` comparte la extracción y el ordenamiento de muestras
entre el cálculo de ambos filtros y la inspección local. El generador de ruido
se reinicia por ensayo para conservar la misma realización entre ventanas.
`operations/morphology.py` reduce las posiciones activas con OR o AND.
Las composiciones devuelven también la primera pasada y mantienen el
borde negro incluso en la segunda.

`lab/local_filters.py` extrae el plano y calcula errores, máscaras y recuentos.
`app/local_filters.py` usa el proceso de cálculo común y el ciclo de vida de
los estudios de la ventana principal. Al cambiar parámetros se invalida la
salida anterior. Solo la inspección de hasta 49 muestras se ejecuta en Qt.
El diálogo acepta únicamente una salida vigente, completa y elegida de forma
explícita en Experimentos. La región máxima de 512 × 512 se toma del centro.

## Etapa 9E · Filtro de membrana

La [práctica 9E](laboratorio-9e.md) recibe el plano y el espectro sin centrar
del mismo análisis vigente de Fourier. El motor de membrana reutiliza la
respuesta del laplaciano de cuatro vecinos. Calcula una ganancia de primer
orden en esa respuesta, preserva el espectro y mide el residuo por diferencias
espaciales sobre la parte real de la inversa. El proceso de cálculo devuelve
la solución y los mapas de visualización a través de `lab/membrane.py`.
Se centran las frecuencias solo en el mapa de ganancia.

El diálogo conserva la solución al cambiar de vista sin modificar λ.
Un cambio de peso invalida la promoción hasta recibir el resultado actualizado.
Los ejemplos de eventos, estimación gaussiana y señales de hasta 512 muestras
son independientes de la sesión. El motor 1D usa Thomas para extremos libres
y Fourier para el anillo. Las dos condiciones se comprueban en el espacio.
El modelo bidimensional utiliza el anillo en cada eje.

## Etapa 10 · Registro paramétrico

El [laboratorio](../image_processing/lab/registration.py) prepara la referencia
y una móvil simulada o leída por el decodificador existente. La transformación
conocida se usa para generar la móvil y evaluar la estimación. El
[motor](../image_processing/operations/registration.py) recibe únicamente
los dos planos grises y la configuración del ajuste. Acumula las ecuaciones
normales en coordenadas centradas y conserva el historial de pasos aceptados.
El [solucionador](../image_processing/operations/normal_equations.py) opera
con escalares y comprueba el rango antes de aplicar la amortiguación.

El [diálogo](../image_processing/app/registration.py) separa la preparación
del par y el ajuste en dos trabajos cancelables. Cambiar el método permite
reutilizar el par. Modificar la simulación o abrir otra móvil invalida
también las imágenes. Las vistas de diferencias y la tabla de iteraciones
usan el resultado vigente sin repetir el cálculo. Registro y Filtrado
comparten la promoción explícita de un plano completo. La
[guía](registro.md) documenta la dirección del mapa y el soporte común.

## Etapa 11 · Estereoscopía

Registro y Estéreo comparten el [recorte central](../image_processing/lab/pairs.py)
y la validación de dimensiones al cargar el segundo archivo. El
[laboratorio](../image_processing/lab/stereo.py) separa preparación del par,
estimación y triangulación. El motor de búsqueda recibe dos planos grises y
la configuración de ventanas. La disparidad conocida queda reservada para
evaluar el resultado y para su vista comparativa.

Las disparidades enteras conservan el cero como dato válido y reservan −1
para los descartes. La profundidad en metros y las vistas de 8 bits se
almacenan por separado. Cambiar la calibración reutiliza la correspondencia.
Cambiar la métrica o ventana reutiliza el par. Una nueva simulación o un
archivo distinto invalida ambos resultados. El [diálogo](../image_processing/app/stereo.py)
solo permite promover la vista de disparidad estimada sobre la imagen
completa. La [práctica](estereoscopia.md) detalla los supuestos geométricos.

## Etapa 11B · Cámara

El [motor de cámara](../image_processing/operations/camera.py) opera con
escalares y tuplas, sin Qt ni estado. Separa el sensor físico, la matriz K,
la pose y la proyección homogénea. Reutiliza el álgebra de 3 × 3 de la etapa 5
y conserva el píxel continuo hasta pedir su índice. El centro reutiliza el
espacio nulo de 5B y la RQ aplica tres giros. La
[estimación](../image_processing/operations/camera_fit.py) normaliza los puntos,
resuelve el DLT de 3D a 2D con el mismo espacio nulo y rechaza degeneraciones. Una imagen en el infinito
se representa con `None`. La [guía](camara-11b.md) fija ejes, unidades y
tolerancias.

El [estudio](../image_processing/lab/camera_study.py) genera las escenas con
ruido de semilla fija y separa los puntos reservados. El
[diálogo](../image_processing/app/camera.py) y su
[plano de imagen](../image_processing/app/camera_view.py) no usan la imagen de
la sesión ni encadenan resultados. Con menos de 40 puntos, todo se calcula en
el hilo de la interfaz.

## Etapa 12 · Flujo óptico

Registro y Flujo comparten la preparación de pares, la
[pirámide binomial y la interpolación bilineal](../image_processing/operations/pyramid.py).
El [motor local](../image_processing/operations/optical_flow.py) estima
un vector por centro con aritmética escalar. Devuelve el estado y los
sistemas resueltos por nivel. Solo el estado `ok` permite interpretar
las componentes. El [laboratorio](../image_processing/lab/flow.py) usa
la matriz simulada para evaluar los destinos tras calcular el campo.

La [lectura de secuencias](../image_processing/adapters/sequence.py) ordena los
archivos, exige el mismo tamaño y conserva solo el plano gris central.

El [diálogo](../image_processing/app/flow.py) separa la preparación y la
estimación en tareas cancelables, una por par de fotogramas. Cambiar la rejilla, ventana, niveles o
iteraciones conserva el par. Cambiar la simulación o el archivo descarta
ambos resultados. El [lienzo](../image_processing/app/flow_canvas.py)
dibuja las flechas en coordenadas de imagen y el
[inspector](../image_processing/app/flow_detail.py) consulta el historial
sin recalcular. El campo conserva valores fraccionarios. Solo se puede
encadenar el segundo plano gris completo de un único par tras una estimación
con vectores válidos. La [práctica](flujo-optico.md) explica los criterios de descarte.

## Etapa 13A · Umbral y regiones

El [umbral de Otsu](../image_processing/operations/otsu.py) solo recibe los 256
conteos. Las [regiones](../image_processing/operations/components.py) y la
[coincidencia de máscaras](../image_processing/operations/overlap.py) reciben
planos de 0 y 255. Los tres motores ignoran la escena y la interfaz. El
[laboratorio](../image_processing/lab/segmentation.py) genera las figuras con
el ruido de 9C, reutiliza el umbral de la etapa 3 y prepara las vistas.

El [diálogo](../image_processing/app/segmentation.py) recalcula en el proceso
hijo al cambiar un parámetro y descarta la respuesta anterior. Seleccionar un
píxel solo consulta etiquetas y medidas ya calculadas. La máscara filtrada se
puede encadenar cuando procede de la imagen completa del experimento. La
[práctica](segmentacion.md) define los empates, la conectividad y los límites.

## Etapa 13B · Crecimiento de regiones

El [motor](../image_processing/operations/region_growing.py) recibe un plano,
las semillas y el criterio, y devuelve etiquetas, pasos y medidas. El
[laboratorio](../image_processing/lab/region_growing.py) aplica antes la
mediana de 9D y comparte con 13A los colores y la comparación de máscaras.

El [diálogo](../image_processing/app/region_growing.py) se abre desde Segmentar
con el plano ya calculado y conserva las medianas obtenidas mientras está
abierto. Cada semilla nueva invalida el resultado y descarta la respuesta
pendiente. Los errores del proceso llegan al diálogo activo. La máscara vuelve
al experimento a través de Segmentar. La [práctica](crecimiento-regiones.md)
define el orden de admisión y los límites.

## Etapa 14A · Puntos

El [motor](../image_processing/operations/structure_tensor.py) reutiliza los
núcleos y la convolución por eje de 7D. Separa el tensor, la respuesta y la
búsqueda de máximos, que solo recibe una matriz y un margen. El
[laboratorio](../image_processing/lab/corners.py) genera la escena de esquinas
con el ruido de 13A, clasifica cada ventana y empareja los puntos.

El [diálogo](../image_processing/app/corners.py) encadena dos trabajos en el
proceso hijo. El primero calcula el tensor y el segundo detecta los puntos.
Cambiar la respuesta, el umbral, la separación o el contraste repite solo el
segundo. Seleccionar un píxel lee el tensor vigente y dibuja los gradientes de
su ventana. La salida es una lista de puntos y no se promueve al experimento. La
[práctica](puntos.md) define los criterios y los límites.

## Etapa 14B · Bordes

El [motor](../image_processing/operations/edges.py) separa el gradiente, la
supresión de no máximos y la histéresis. Une los bordes débiles con las regiones
conectadas de 13A. El [laboratorio](../image_processing/lab/edges.py) mide la
distancia de cada borde a los contornos continuos de la escena de 14A.

Puntos y [Bordes](../image_processing/app/edges.py) comparten una
[base](../image_processing/app/scene_dialog.py) con la entrada, las cuatro vistas
y los dos trabajos, uno costoso y otro de detección. Bordes se abre desde Puntos
con la misma escena, canal y ruido. Los umbrales reutilizan el gradiente. La
máscara de una imagen completa se puede encadenar en el experimento. La
[práctica](bordes.md) define los empates y los límites.

## Etapa 14C · Rectas

El [motor](../image_processing/operations/hough_lines.py) separa la votación, la
búsqueda de máximos y los segmentos. Recibe los bordes como una lista de puntos
con la dirección de su gradiente. El ajuste de cada segmento reutiliza el vector
propio de 14A. El [laboratorio](../image_processing/lab/lines.py) obtiene los
bordes con el recorrido de 14B y empareja los segmentos con los lados conocidos.

[Rectas](../image_processing/app/lines.py) se abre desde Bordes con la misma
entrada, σ y umbrales. Usa la base común con tres vistas enlazadas y el
[acumulador](../image_processing/app/line_canvas.py) en la cuarta celda. Cambiar
los votos mínimos, los duplicados o la longitud reutiliza el acumulador. La salida
es una lista de segmentos y no se encadena. La [práctica](rectas.md) define el
modelo y los límites.

## Etapa 14D · Círculos

El [motor](../image_processing/operations/hough_circles.py) recibe la misma lista
de bordes que 14C y guarda un plano de votos por radio. Separa la votación, la
búsqueda de centros y el ajuste. El [laboratorio](../image_processing/lab/circles.py)
genera una escena propia y le aplica el recorrido de 14B.

[Círculos](../image_processing/app/circles.py) se abre desde Bordes con la misma
entrada, σ y umbrales. La cuarta vista muestra el plano del radio elegido con las
coordenadas de la imagen. Cambiar el apoyo, el arco, la separación o el radio visto
reutiliza el acumulador. La salida es una lista y no se encadena. La
[práctica](circulos.md) define el modelo y los límites.

## Etapa 15A · Regularización

El [motor](../image_processing/operations/regularization.py) guarda los vecinos de
cada píxel y aplica la matriz sin construirla. Gauss–Seidel y el gradiente conjugado
comparten ese sistema. La solución directa reutiliza la membrana de 9E. El
[laboratorio](../image_processing/lab/regularization.py) usa la escena de 14A y mide
cada estimación con las mismas funciones.

El [diálogo](../image_processing/app/regularization.py) usa la base de 14. El primer
trabajo plantea el sistema y lo resuelve con Fourier. El segundo ejecuta los métodos
iterativos. Cambiar el método mostrado no repite ningún cálculo. La
[práctica](regularizacion.md) define la parada y los límites.

## Etapa 15B · Datos incompletos

El sistema de 15A admite una máscara que anula la fidelidad en los píxeles perdidos.
Sin máscara el cálculo es el mismo. El [laboratorio](../image_processing/lab/incomplete.py)
quita los píxeles y conserva la imagen completa solo para medir. El
[diálogo](../image_processing/app/incomplete.py) se abre desde Regularización y comparte
con ella [curvas, parada y método mostrado](../image_processing/app/convergence.py). La
[práctica](incompletos.md) define la pérdida y los límites.

## Etapa 15C · Bordes conservados

El [motor](../image_processing/operations/edge_preserving.py) calcula un factor por
conexión y entrega al gradiente conjugado de 15A el producto por la nueva matriz. El
[laboratorio](../image_processing/lab/edge_preserving.py) conserva la membrana del mismo
peso para comparar y separa el error junto a los contornos. El
[diálogo](../image_processing/app/edge_preserving.py) se abre desde Regularización.
Cambiar el modelo, δ, el inicio o los pasos reutiliza la membrana. La
[práctica](bordes-conservados.md) define los modelos y los límites.

## Etapa 16A · Flujo de Horn

El [motor](../image_processing/operations/horn_flow.py) deriva el par, plantea las ecuaciones
normales de u y v y las resuelve con la iteración de Horn o con el gradiente conjugado de 15A.
El [laboratorio](../image_processing/lab/horn_flow.py) simula el movimiento, recorta la franja
donde entra el exterior y mide el error. El [diálogo](../image_processing/app/horn_flow.py)
admite también dos archivos, que se leen en el proceso hijo. Cambiar α, el método o la parada
reutiliza las derivadas. La [práctica](flujo-horn.md) define la energía y los límites.

## Etapa 16B · Horn multiescala

El [motor](../image_processing/operations/multiscale_flow.py) reutiliza la pirámide de la etapa
12 y el sistema de 16A. Cada pasada lee el segundo fotograma con el campo actual, linealiza y
resuelve. Devuelve el campo de todas las pasadas para medirlas en el
[laboratorio](../image_processing/lab/multiscale_flow.py). Las dos prácticas de flujo denso
comparten la simulación, la lectura de archivos y las flechas en una
[base común](../image_processing/app/dense_flow.py). La [práctica](flujo-multiescala.md) define
la linealización y los límites.

## Etapa 17A · Registro proyectivo

El [motor](../image_processing/operations/parametric_registration.py) ajusta los tres modelos por
composición inversa sobre la pirámide de la etapa 12. El
[laboratorio](../image_processing/lab/parametric_registration.py) genera el par, reserva los
puntos de control y mide cada modelo. El
[diálogo](../image_processing/app/parametric_registration.py) cambia de modelo sin repetir el
ajuste. La lectura de dos archivos es [común](../image_processing/app/frames_dialog.py) a las
prácticas de flujo denso. El registro afín de la etapa 10 no cambia, salvo que su
[sistema normal](../image_processing/operations/normal_equations.py) admite otros tamaños. La
[práctica](registro-proyectivo.md) define la homografía y los límites.

El inicio con parejas usa un [módulo](../image_processing/lab/point_links.py) común con la
panorámica y un [ajuste por mínimos cuadrados](../image_processing/operations/point_models.py) para
la traslación y el modelo afín. La [textura](../image_processing/lab/texture.py) sintética es común a
17A y 17B.

## Etapa 17B · Registro no paramétrico

El [motor](../image_processing/operations/demons.py) alterna el empuje de cada píxel y el suavizado
del campo. Reutiliza la lectura desplazada y la ampliación de 16B. El
[laboratorio](../image_processing/lab/deformable_registration.py) deforma la imagen, ajusta los
demonios, Horn multiescala y el modelo afín, y mide puntos de control y pliegues. El
[diálogo](../image_processing/app/deformable_registration.py) se abre desde 17A y dibuja las
rejillas. La [práctica](registro-no-parametrico.md) define el método y los límites.

## Etapa 17C · Panorámica

El motor se reparte en [descriptores y emparejamiento](../image_processing/operations/point_matching.py),
[consenso](../image_processing/operations/ransac.py) y
[lienzo y mezcla](../image_processing/operations/mosaic.py). Reutiliza las esquinas de la 14A, la
homografía por puntos y los registros de 17A y 17B. El registro proyectivo admite ahora un inicio y un
solapamiento mínimo. El [laboratorio](../image_processing/lab/panorama.py) simula las fotos y mide los
dos métodos. Un [adaptador](../image_processing/adapters/photos.py) lee las fotos, las gira y las
reduce. El [diálogo](../image_processing/app/panorama.py) enlaza las vistas en el lienzo común y guarda
el resultado. La [práctica](panoramica.md) define cada paso y los límites.

## Etapa 18A · Clases por histograma

El [motor](../image_processing/operations/histogram_classes.py) trabaja solo con los 256 conteos.
Reparte los niveles por valles, por programación dinámica o con una mezcla de gaussianas. El
[laboratorio](../image_processing/lab/histogram_classes.py) crea la escena de cuatro clases, empareja
las clases estimadas con las conocidas y mide el IoU. El
[diálogo](../image_processing/app/histogram_classes.py) cambia de método sin repetir el cálculo. La
[práctica](clases-histograma.md) define los tres métodos y los límites.

## Etapa 18B · Corte mínimo

El [flujo máximo](../image_processing/operations/max_flow.py) trabaja sobre un grafo cualquiera y la
[energía](../image_processing/operations/label_energy.py) construye el de los píxeles vecinos. El
[laboratorio](../image_processing/lab/graph_cut.py) toma las clases de la 18A y compara el corte, ICM y
la decisión sin vecinos con las mismas medidas. El
[diálogo](../image_processing/app/graph_cut.py) se abre desde la 18A. La [práctica](corte-minimo.md)
define la energía y los límites.

## Etapa 18C · Unión de regiones

El [motor](../image_processing/operations/region_merging.py) une regiones vecinas por aristas o por
energía. El [laboratorio](../image_processing/lab/region_merging.py) reparte sus medias en clases y las
mide junto a los resultados de 18A y 18B, que se calculan una sola vez por escena. El
[diálogo](../image_processing/app/region_merging.py) se abre desde la 18A. La
[práctica](union-regiones.md) reúne la comparación final.

## Etapa 19A · Reconocimiento de figuras

El motor separa las [medidas](../image_processing/operations/shape_features.py) de la
[clase más cercana](../image_processing/operations/nearest_class.py). El
[laboratorio](../image_processing/lab/shape_recognition.py) dibuja las tres hojas, las segmenta con las
funciones de 13A y elige las medidas en validación. El
[diálogo](../image_processing/app/shape_recognition.py) enlaza dos vistas y añade la gráfica de medidas y
la matriz de confusión. La [práctica](figuras.md) define las medidas y los límites.

## Etapa 19B · Figuras desconocidas

El motor de 19A añade los vecinos más cercanos, el umbral de aceptación y la caja mínima. El
[laboratorio](../image_processing/lab/unknown_shapes.py) reutiliza las hojas de 19A, dibuja las figuras que
no se entrenan y fija el umbral en validación. El [diálogo](../image_processing/app/unknown_shapes.py) se
abre desde 19A. Las [gráficas](../image_processing/app/shape_plots.py) son comunes a las dos. La
[práctica](desconocidas.md) define el rechazo y los límites.

## Etapa 20A · Dígitos manuscritos

Un [adaptador](../image_processing/adapters/digits.py) lee los dígitos incluidos en el paquete. El motor
añade la [cuadrícula de 8 × 8](../image_processing/operations/digit_grid.py) y una búsqueda exacta de muestras
cercanas. El [laboratorio](../image_processing/lab/digit_recognition.py) elige los vecinos en validación y mide en
personas distintas. El [diálogo](../image_processing/app/digit_recognition.py) muestra las muestras que votan y
abre un [lienzo](../image_processing/app/drawing.py) para dibujar. La [práctica](digitos.md) describe los datos y
los límites.

## Etapa 20B · Perceptrón multicapa

El [motor](../image_processing/operations/perceptron.py) contiene la propagación, los gradientes y su comprobación
numérica. El [laboratorio](../image_processing/lab/digit_network.py) entrena con el campo de la 20A y devuelve la red
con su configuración. El [diálogo](../image_processing/app/digit_network.py) hereda del de la 20A y entrega la red al
cálculo siguiente, que solo entrena de nuevo si cambió la configuración. La [práctica](perceptron.md) deduce
los gradientes.

## Etapa 20C · Red convolucional

El [motor](../image_processing/operations/convolution_network.py) añade ventanas, zonas y los gradientes de los
filtros. Comparte con la 20B la salida y la comprobación numérica. El
[laboratorio](../image_processing/lab/digit_convolution.py) usa el mismo entrenamiento y la misma medición que la
20B. El [diálogo](../image_processing/app/digit_convolution.py) cambia los controles y las tarjetas. La
[práctica](convolucional.md) compara los tres métodos.

## Etapa 21A · Rostros sintéticos

Un [generador](../image_processing/lab/faces.py) dibuja personas y fotos con semillas fijas. El motor añade el
[ajuste de semejanza](../image_processing/operations/point_models.py), el
[recorte alineado](../image_processing/operations/face_patch.py) y la
[decisión sobre parejas](../image_processing/operations/verification.py). El
[laboratorio](../image_processing/lab/face_verification.py) fija el umbral con unas personas y mide con otras. El
[diálogo](../image_processing/app/face_verification.py) no acepta imágenes propias. La [práctica](rostros.md)
define los errores y los límites.

## Etapa 21B · Galería de rostros

El motor añade las [componentes principales](../image_processing/operations/principal_components.py), con los
autovectores por el método de Jacobi. El [laboratorio](../image_processing/lab/face_identification.py) separa las
personas que enseñan las caras propias, las que fijan el umbral y las de prueba. Las fotos dibujadas se reutilizan si
no cambian la luz ni el ruido. El [diálogo](../image_processing/app/face_identification.py) se abre desde la 21A y
comparte con ella una [base](../image_processing/app/synthetic_faces.py) sin fotografías. La [práctica](galeria.md)
define los resultados y los límites.

## Etapa 21C · Fotografías reales

El [lector](../image_processing/adapters/muct.py) reduce las fotos de una carpeta local en el proceso hijo. El
[laboratorio](../image_processing/lab/face_photos.py) reparte las personas y reutiliza la medición de la 21A. Los
diálogos de la 21A y de las [fotos](../image_processing/app/face_photos.py) comparten una
[base](../image_processing/app/verification_dialog.py). La carpeta elegida solo se recuerda mientras la aplicación está
abierta. La [práctica](fotos-reales.md) define las condiciones del corpus y los límites.

## Etapa 21D · Red que compara rostros

El [motor](../image_processing/operations/siamese.py) añade la salida de norma 1, la pérdida de contraste, sus
gradientes y la inercia. Comparte con la 20B la forma de la red y la comprobación numérica. El
[laboratorio](../image_processing/lab/face_network.py) separa a las personas que enseñan, validan y miden, y conserva
el entrenamiento si solo cambia el umbral. El [diálogo](../image_processing/app/face_network.py) usa la base de la 21A
y la carpeta de la 21C. La [práctica](red-rostros.md) define los resultados y los límites.

## Encuadre de Visión II

La [base común](../image_processing/app/scene_dialog.py) conserva la imagen original y ofrece su recorte
central o una copia reducida, que el proceso hijo calcula una vez por práctica. Una práctica hija recibe la
original y reduce a su propio límite. El [lector](../image_processing/adapters/images.py) endereza cada foto
según la orientación de la cámara. La [guía](fotografias.md) explica cuándo usar cada encuadre.

## Menú de Visión II

La barra principal reúne las prácticas de Visión II en un menú. Ctrl+P, Ctrl+U, Ctrl+J, Ctrl+B,
Ctrl+Shift+P, Ctrl+Shift+G, Ctrl+Shift+R, Ctrl+Shift+N, Ctrl+Shift+M,
Ctrl+Shift+L y Ctrl+Shift+F las abren sin desplegarlo.

## Componentes del laboratorio

El motor puede probarse sin abrir ventanas. La aplicación de escritorio usa Python 3.13 y PyQt6.

| Componente | Responsabilidad y límite |
| --- | --- |
| `image_processing/core/` | Contrato de forma y tipo de imagen. Independiente de Qt, archivos y sesiones. |
| `image_processing/operations/` | Funciones puras de color, estadísticas, intensidad, ventanas, interpolación y geometría. Dependen del núcleo y de aritmética básica. |
| `image_processing/lab/` | Mantiene la sesión y decide qué solicitudes y respuestas siguen vigentes. |
| `image_processing/adapters/` | Decodifica imágenes, genera patrones y ejecuta tareas. El proceso hijo decodifica con Qt y entrega matrices al visor. |
| `image_processing/app/` | Presenta controles, vistas, histograma e inspector. Envía acciones a la sesión y representa el estado confirmado. |

### Contratos numéricos

- **Operaciones.** Cada transformación produce una imagen independiente de la entrada. El histograma entrega 256 conteos enteros por canal. La suma por canal debe igualar el número de píxeles.
- **Cálculo manual.** NumPy permite reservar y copiar arreglos, consultar sus formas y tipos y acceder por índice. Los algoritmos usan recorridos propios y funciones escalares. Se excluyen las reducciones vectorizadas, `numpy.linalg`, `numpy.fft`, OpenCV y los filtros de Qt.
- **Precisión.** Convertir cada muestra a entero o real de Python antes de operar. Acumular con precisión ampliada y cuantizar una sola vez al generar la imagen. Redondear los medios hacia arriba y saturar al intervalo de 0 a 255. En [Fourier](fourier.md) se mide el error complejo antes de cuantizar.
- **Coordenadas.** Leer la matriz como `imagen[y, x]`, con origen en el centro del píxel superior izquierdo, columna hacia la derecha y fila hacia abajo. El zoom solo modifica la vista.
- **Geometría.** Compartir el recorrido inverso entre las transformaciones afines y proyectivas. Para cada píxel de destino, localizar su origen y aplicar vecino más cercano o interpolación bilineal. Mantener inicialmente las dimensiones de entrada. Rechazar matrices singulares y asignar fondo si la división homogénea es inválida. Explicitar el borde, el centro de giro, el sentido angular y el desempate del vecino.

### Sesión y ejecución

El experimento distingue original, entrada activa, vista previa y resultado completo. Esta secuencia usa una imagen uniforme.

| Acción | Entrada activa | Resultado |
| --- | ---: | --- |
| Abrir la imagen | 100 | Ninguno |
| Aplicar brillo +20 | 100 | 120 |
| Cambiar a +30 | 100 | Vista previa de 130 |
| Aplicar +30 | 100 | 130 |
| Usar el resultado como entrada | 130 | Ninguno |
| Aplicar negativo | 130 | 125 |
| Restablecer | 100 | Ninguno |

### Casos de control

- En una imagen constante de 90, la media de 3 × 3 en una esquina da 40 con extensión de ceros y 90 con réplica del borde.
- En `[[0,10],[20,30]]`, la interpolación bilineal en `(0.25, 0.5)` da 12.5 antes de cuantizar y 13 después. Comparar cálculos flotantes pequeños con tolerancia absoluta de 10⁻⁹ y enteros por igualdad exacta.
- La transformación identidad debe preservar incluso la última fila y columna. Incluir imágenes rectangulares, de una fila y de 1 × 1.
- Probar cancelación, error, respuesta tardía y cierre mediante tareas controladas. Verificar un arranque real con `spawn` y la atención de eventos durante el cálculo. Medir tiempo y memoria antes de fijar límites de tamaño.
