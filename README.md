# image-processing

Laboratorio de procesamiento digital de imágenes y visión computacional. Cada
práctica conecta una ecuación, un cálculo pequeño que se pueda comprobar a
mano y un experimento interactivo.

**Etapa 1 · Del archivo al píxel.** El visor PyQt6 permite abrir imágenes,
generar cinco patrones, separar canales RGB, calcular el promedio en gris e
inspeccionar la matriz de 5 × 5 que rodea al píxel seleccionado.
**Comparar RGB** muestra los tres canales en color o en intensidad junto con
la imagen recompuesta. El zoom y la selección se sincronizan en los cuatro paneles.

**Etapa 1B · Representación.** En el inspector de una imagen RGB, abre
**Matriz RGB y PPM…**. Elige seis píxeles de Lena o el ejemplo de colores,
edita una copia y compara las tripletas con su texto P3. La
[práctica de representación](docs/representacion.md) muestra cómo abrir
archivos PPM ASCII y contrastar operadores puntuales y de ventana.

**Etapa 2 · Experimentos.** Compara la entrada y la salida de brillo o
negativo. **Aplicar** calcula a resolución completa y **Usar resultado como
entrada** permite encadenar. La [segunda práctica](docs/experimentos.md)
muestra por qué el negativo de 100 da 155 y el de 100 con brillo +20 da 135.

**Etapa 3 · Intensidad.** Compara el contraste, el rango 10–50, la
sigmoide y el umbral. Activa **Histogramas** para inspeccionar los 256
niveles de la entrada y la salida. La [tercera práctica](docs/intensidad.md)
incluye experimentos con Lena en RGB y en gris.

**Etapa 4 · Vecindades.** En **Experimentos → Vecindades** compara la media
y el filtro binomial con ventanas impares de 1 × 1 a 15 × 15. Elige entre
ceros, réplica y reflexión. **Ver cálculo** muestra las muestras, los pesos
y los productos del píxel seleccionado. Sigue la [práctica con Lena](docs/vecindades.md).

**Etapa 5 · Geometría.** En **Experimentos → Geometría** aplica una rotación,
traslación, escala, cizalla u homografía. Compara vecino más cercano y bilineal.
**Matriz 3 × 3…** permite componer operaciones. **Ver cálculo** explica cómo se
obtiene cada píxel de salida. La [práctica de geometría](docs/geometria.md)
incluye el ejemplo proyectivo de Lena de la figura 1.20.

**Etapa 5B · Geometría por puntos.** En **Geometría → Explorar 5B…**
compara el mapeo directo con el inverso, reconstruye una imagen desde
coordenadas log-polares y estima una homografía. La [práctica 5B](docs/geometria-5b.md)
muestra cómo reservar puntos para medir el error de predicción.

**Etapa 6 · Validación.** La [guía de validación](docs/validacion.md) recorre
las prácticas con Lena local o con Ondas RGB. Incluye controles de
precisión, cancelación, cierre y consumo de memoria.

**Etapa 7 · Convolución y correlación.** En **Experimentos** elige un
núcleo de 3 × 3, edita los pesos y comprueba cómo cambia el relieve de
Lena al girar el núcleo. La [práctica de convolución](docs/convolucion.md)
incluye un impulso para comprobar la orientación a mano.

**Etapa 7B · Señales y sistemas.** Abre **Señales** para recorrer una fila
o columna, separar las partes par e impar y comparar operadores. La
[práctica interactiva](docs/laboratorio-7b.md) enlaza las gráficas con
los ejemplos de [señales](docs/senales.md) y [sistemas](docs/sistemas.md).

**Etapa 7C · Correlación y convolución.** En **Señales → Perfil de imagen →
Explorar 7C…** recorre cada producto, compara tres políticas de borde y
localiza máximos empatados. La [práctica 7C](docs/laboratorio-7c.md)
conecta los perfiles con las sumas por fila del inspector 2D y permite
medir ganancia y fase de un filtro.

**Etapa 7D · Suavizado y derivadas.** Pulsa **Derivadas** para comparar
caja, binomial y gaussiana, inspeccionar el gradiente y leer la curvatura.
La [práctica 7D](docs/laboratorio-7d.md) incluye una rampa, un escalón,
una rueda de orientación y los núcleos de Hermite hasta sexto orden.

**Etapa 7E · Imágenes integrales.** Pulsa **Integral** para sumar
cualquier rectángulo con cuatro lecturas, compararlo con la suma directa
y explorar los prefijos del [ejemplo 4.7.1](docs/laboratorio-7e.md).
Las vistas de suma y media muestran cómo cambia el área en los bordes.

**Etapa 8 · Fourier.** Abre **Fourier** para comparar la DFT directa con
la FFT radix 2. Inspecciona la magnitud, la fase, el aporte de un píxel
y el error de la inversa. La [práctica con Lena](docs/fourier.md) comienza
con la imagen completa y después compara los métodos en un recorte central.

**Etapa 8B · Experimentos de Fourier.** En **Fourier → Explorar 8B…**,
reconstruye una fila por armónicos, recorre las mariposas de la FFT y
contrasta pares e identidades. La [guía 8B](docs/laboratorio-8b.md) incluye
los ejemplos 2D y la comparación de convolución circular y lineal.

**Etapa 8C · Muestreo y aliasing.** En **Fourier → Muestreo 8C…** compara
el diezmado directo con el prefiltro ideal. Estudia el efecto de la fase
en Nyquist y reconstruye una fila con sinc. La [guía 8C](docs/laboratorio-8c.md)
incluye los trenes de impulsos, las réplicas y los ejemplos de Calderón.

**Etapa 8D · Coseno.** En **Fourier → Coseno 8D…** compara la DCT global
y la DCT por bloques de 8 × 8 con igual número de coeficientes. Inspecciona
máscaras y errores, cambia de base en una fila y reproduce el filtrado
de una señal con ruido en la [guía 8D](docs/laboratorio-8d.md).

**Etapa 8E · Wavelets.** En **Fourier → Wavelets 8E…** separa
aproximación y detalles con Haar. Compara las tres máscaras de la figura
6.20 con las dos DCT a igual retención y experimenta con los umbrales de
una señal de ocho muestras en la [guía 8E](docs/laboratorio-8e.md).

**Etapa 9 · Filtrado espacial y frecuencial.** En **Fourier → Filtrado…**
compara la convolución circular con la inversa del espectro filtrado.
La [práctica con Lena](docs/filtrado.md) separa detalles y fondo con los
filtros de media, binomial, ideal, gaussiano y Butterworth.

**Etapa 9B · Bandas y orientación.** En **Fourier → Bandas 9B…** gira
una pareja de gaussianas, separa paso y rechazo, explora la respuesta
compleja de Gabor y recupera un tono de 100 Hz. La [guía 9B](docs/laboratorio-9b.md)
relaciona frecuencias, franjas y posiciones en la DFT.

**Etapa 9C · Restauración con Wiener.** En **Fourier → Wiener 9C…** compara
la inversión directa y dos regularizaciones sobre la misma imagen degradada.
La [práctica 9C](docs/laboratorio-9c.md) muestra cómo interpretar la ganancia,
los errores y las frecuencias que se pierden con el desenfoque.

**Etapa 9D · Mediana y morfología.** En **Filtros 9D** compara la media y la
mediana sobre el mismo ruido sal y pimienta. Inspecciona los vecinos
ordenados y prueba dilatación, erosión, apertura, cierre y borde exterior
con la [guía 9D](docs/laboratorio-9d.md).

**Etapa 9E · Filtro de membrana.** En **Fourier → Membrana 9E…** varía λ
y comprueba el equilibrio entre fidelidad y suavidad. La [guía 9E](docs/laboratorio-9e.md)
compara extremos libres y periódicos y relaciona la estimación de imágenes
con la regla de Bayes, ML y MAP.

**Etapa 10 · Registro paramétrico.** Abre **Registro** para alinear una
segunda imagen o simular movimiento con seis controles afines. La
[práctica con Lena](docs/registro.md) compara Gauss–Newton y
Levenberg–Marquardt, muestra la matriz estimada y mide las diferencias
antes y después sobre los mismos píxeles. La [guía 10B](docs/laboratorio-10b.md)
revisa el jacobiano, el error en las esquinas, la convergencia y la textura.

**Etapa 11 · Estereoscopía.** Abre **Estéreo** para comparar ventanas
por SAD o SSD y explorar la disparidad y la profundidad. La
[práctica con Lena](docs/estereoscopia.md) simula un par con geometría
conocida. También puedes cargar dos capturas rectificadas y usar su calibración.

**Etapa 11B · Cámara.** La [guía de cámara](docs/camara-11b.md)
proyecta puntos de una escena a un sensor CCD desde Python, relaciona la
disparidad con la profundidad, estima P desde puntos 3D–2D y separa de ella
el centro, K y la rotación. Pulsa **Cámara** para verlo en la interfaz.

**Etapa 12 · Flujo óptico.** Abre **Flujo** para estimar desplazamientos
locales con Lucas–Kanade. La [práctica con Lena](docs/flujo-optico.md)
compara uno y tres niveles de pirámide, permite inspeccionar las ecuaciones
de cada flecha y mide el error frente al movimiento simulado. También puedes
abrir una secuencia de imágenes y reproducir el campo de cada par.

**Etapa 13A · Segmentación.** Pulsa **Segmentar** para elegir un umbral con
Otsu, agrupar los píxeles conectados y medir cada región. La
[práctica de segmentación](docs/segmentacion.md) usa figuras de máscara
conocida para ver qué corrige el área mínima y por qué falla un umbral único
con luz desigual.

**Etapa 13B · Semillas.** En **Segmentar → Semillas 13B…** pulsa la imagen
para colocar semillas y observa cómo crece cada región. La
[práctica de crecimiento](docs/crecimiento-regiones.md) compara tres criterios
de semejanza y muestra cuándo una región se derrama sobre el fondo.

**Etapa 14A · Puntos.** Con **Visión II → Puntos y líneas** empieza el segundo
curso. El tensor de estructura distingue zonas planas, bordes y esquinas. La
[práctica de puntos](docs/puntos.md) compara Harris y Shi–Tomasi sobre catorce
esquinas conocidas y mide cuánto se desplazan al suavizar.

**Etapa 14B · Bordes.** En **Puntos y líneas → Bordes 14B…** el gradiente se adelgaza y
dos umbrales deciden qué trazos se conservan. La
[práctica de bordes](docs/bordes.md) mide el contorno recuperado y prepara el
mapa con el que vota Hough.

**Etapa 14C · Rectas.** En **Bordes → Rectas 14C…** cada borde vota por las
rectas que pasan por él. La [práctica de rectas](docs/rectas.md) enlaza cada
segmento con su celda del acumulador y mide el error sobre catorce lados.

**Etapa 14D · Círculos.** En **Bordes → Círculos 14D…** cada borde vota por
centros con radio fijo o variable. La [práctica de círculos](docs/circulos.md)
mide centro y radio, y cierra la unidad 1 de Visión II.

**Etapa 15A · Regularización.** En **Visión II → Regularización** la membrana de 9E
se resuelve con Gauss–Seidel, gradiente conjugado y Fourier. La
[práctica de regularización](docs/regularizacion.md) compara residuos, iteraciones
y error de reconstrucción.

**Etapa 15B · Datos incompletos.** En **Regularización → Datos incompletos 15B…** se
quitan píxeles al azar o por bloques y se recuperan con la membrana. La
[práctica de datos incompletos](docs/incompletos.md) mide el error donde no había dato.

**Etapa 15C · Bordes conservados.** En **Regularización → Bordes 15C…** la suavidad cede
donde hay un salto. La [práctica de bordes conservados](docs/bordes-conservados.md) mide
el error junto a los contornos y cierra la unidad 2 de Visión II.

**Etapa 16A · Flujo óptico denso.** En **Visión II → Flujo de Horn** se calcula un vector por
píxel entre dos fotogramas simulados o propios. La [práctica de Horn](docs/flujo-horn.md)
mide el error frente al movimiento conocido y completa las zonas sin textura.

**Etapa 16B · Horn multiescala.** En **Flujo de Horn → Multiescala 16B…** una pirámide recupera
desplazamientos de varios píxeles. La [práctica multiescala](docs/flujo-multiescala.md) muestra
el error de cada pasada y cierra la unidad 3 de Visión II.

**Etapa 17A · Registro afín y proyectivo.** En **Visión II → Registro proyectivo** se ajustan
tres modelos al mismo par. La [práctica de registro proyectivo](docs/registro-proyectivo.md)
los compara en puntos de control que el método no recibe. Con movimientos grandes puede partir
de parejas de puntos.

**Etapa 17B · Registro no paramétrico.** En **Registro proyectivo → No paramétrico 17B…** cada
píxel tiene su propio desplazamiento. La [práctica no paramétrica](docs/registro-no-parametrico.md)
muestra la rejilla deformada y detecta pliegues.

**Etapa 17C · Panorámica.** En **Visión II → Panorámica** se unen varias fotos, simuladas o propias,
en una más ancha. La [práctica de panorámica](docs/panoramica.md) compara el registro proyectivo con
la corrección no paramétrica y cierra la unidad 4 de Visión II.

**Etapa 18A · Segmentación por histogramas.** En **Visión II → Segmentación por clases** se reparten
los niveles en varias clases por valles, Otsu y mezcla de gaussianas. La
[práctica de clases](docs/clases-histograma.md) mide cada método y el límite de mirar solo el nivel.

**Etapa 18B · Corte mínimo.** En **Segmentación por clases → Corte mínimo 18B…** cada píxel también
mira a sus vecinos. La [práctica de corte mínimo](docs/corte-minimo.md) resuelve la segmentación como un
flujo en un grafo y la compara con ICM.

**Etapa 18C · Unión de regiones.** En **Segmentación por clases → Unión de regiones 18C…** primero se
forman las regiones y después las clases. La [práctica de unión de regiones](docs/union-regiones.md)
compara todos los métodos de la etapa y cierra el programa de Visión II.

**Etapa 19A · Reconocimiento de figuras.** En **Visión II → Reconocer figuras** cada región se describe con
pocas medidas y recibe la clase más cercana. La [práctica de figuras](docs/figuras.md) compara qué medidas
resisten el giro y el cambio de tamaño con figuras reservadas para la prueba.

**Etapa 19B · Figuras desconocidas.** En **Reconocer figuras → Desconocidas 19B…** el método puede rechazar
una figura que no se entrenó. La [práctica de desconocidas](docs/desconocidas.md) compara vecinos y centros,
y muestra los dos errores que produce el umbral.

**Etapa 20A · Dígitos manuscritos.** En **Visión II → Dígitos manuscritos** se reconocen dígitos reales por
centros y vecinos más cercanos, y se puede dibujar uno propio. La [práctica de dígitos](docs/digitos.md) mide el
acierto con personas que no participaron en el entrenamiento. Los [datos](image_processing/data/README.md) son de
UCI, con licencia CC BY 4.0.

**Etapa 20B · Perceptrón multicapa.** En **Visión II → Red neuronal** una red con una capa oculta aprende los mismos
dígitos. La [práctica del perceptrón](docs/perceptron.md) deduce los gradientes, los comprueba con diferencias
finitas y muestra el error de cada época.

**Etapa 20C · Red convolucional.** En **Visión II → Red convolucional** los filtros recorren la imagen y la red tolera
que el dígito se mueva. La [práctica convolucional](docs/convolucional.md) la compara con los métodos anteriores.

**Etapa 21A · Rostros sintéticos.** En **Visión II → Rostros sintéticos** se decide si dos rostros son de la misma
persona. La [práctica de rostros](docs/rostros.md) los alinea por puntos, corrige la luz y mide las falsas
aceptaciones y los falsos rechazos con personas reservadas. No usa fotografías reales.

**Etapa 21B · Galería de rostros.** En **Rostros sintéticos → Galería 21B…** cada consulta se busca entre las personas
inscritas y se puede rechazar. La [práctica de la galería](docs/galeria.md) obtiene las caras propias a mano y mide las
personas ausentes que se aceptan.

**Etapa 21C · Fotografías reales.** **Rostros sintéticos → Fotos 21C…** repite la verificación con las fotos de MUCT,
un corpus de voluntarios que se descarga aparte. La [práctica con fotos](docs/fotos-reales.md) las lee de una carpeta
local, no las guarda y muestra por qué unas fotos hechas seguidas pueden dar un resultado engañoso.

**Etapa 21D · Red que compara rostros.** En **Rostros sintéticos → Red 21D…** una red siamesa pequeña aprende a acercar
las fotos de una misma persona. La [práctica de la red](docs/red-rostros.md) la entrena a mano con dibujos o con MUCT y
la compara con las caras propias y con el recorte sin aprender.

**Repaso con fotografías.** Las prácticas de Visión II aceptan fotos grandes, completas y reducidas o en su
recorte central. La [guía de fotografías](docs/fotografias.md) explica el encuadre y propone tres
experimentos.

## Ejecutar el laboratorio

Desde la raíz del repositorio, con Python 3.13 en macOS o Linux, prepara un
entorno aislado.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --only-binary=:all: -r requirements.txt
python -m pip check
python -m image_processing
```

Al arrancar sin argumentos, el laboratorio abre la copia local de Lena en
`~/Pictures/image-processing/lena.jpg` si existe. El botón **Lena** permite
volver a ella. La [muestra de OpenCV](https://github.com/opencv/opencv/blob/4.x/samples/data/lena.jpg)
es opcional y se guarda fuera del repositorio. La aplicación funciona sin
red y usa **Ondas RGB** en equipos sin la muestra. También puedes pasar
una imagen propia con `python -m image_processing /ruta/imagen.png`.

Para comprobar el promedio a mano, elige **Generar patrón → Barras RGB** y selecciona la barra roja. Cambia a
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

Las pruebas usan datos sintéticos. Los textos docentes y las
fotografías personales se conservan fuera del repositorio.
