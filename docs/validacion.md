# Etapa 6 · Validación del laboratorio

La revisión de v0.1.0 cubre el visor, el encadenamiento explícito, la
intensidad, las vecindades y la geometría. A partir de la etapa 7 el
recorrido añade convolución y correlación. Las etapas 8 y 9 incorporan
Fourier y filtrado. Las etapas 10 a 13 añaden registro afín, estereoscopía,
flujo óptico y segmentación. La etapa 14 inicia Visión II con puntos y bordes. Registra el commit probado,
el sistema, las versiones y cualquier fallo antes de decidir la publicación.

## Empezar en un entorno limpio

Desde la raíz del repositorio en macOS o Linux, elige un directorio nuevo
fuera del repositorio para el entorno. En Linux hacen falta también las
[bibliotecas del sistema que instala CI](../.github/workflows/test.yml).

```sh
git rev-parse HEAD
python3.13 -m venv ../venv-validacion
source ../venv-validacion/bin/activate
python -VV
python -m pip install --no-cache-dir --only-binary=:all: -r requirements.txt
python -m pip check
python -m pip freeze
QT_QPA_PLATFORM=offscreen python -B -m unittest discover -s tests -v
python -B -m validation.reference
```

Comprueba que se ejecutaron pruebas y que todas las prácticas terminaron
con código de salida 0. GitHub Actions usa el patrón sintético **Ondas RGB**
de 512 × 512. El [recorrido](../validation/reference.py) activa los controles
de PyQt6 y espera al proceso real. Cada tiempo incluye la aplicación de las
operaciones, las transferencias y las verificaciones de esa práctica.

## Repetir con Lena en local

Usa la [copia local](../README.md#ejecutar-el-laboratorio) de 512 × 512.
El primer comando exige esa muestra. El segundo abre la interfaz para
revisar el zoom, las etiquetas y los diálogos con el ratón y el teclado.

```sh
python -B -m validation.reference --lena
python -B -m image_processing
```

| Práctica | Control automático | Revisión visual |
| --- | --- | --- |
| [Visor](del-archivo-al-pixel.md) | Igualdad de cada plano y de la recomposición al alternar las paletas | El zoom y la selección se sincronizan en los cuatro paneles. |
| [Matriz RGB y PPM](representacion.md) | Reconstruir seis tripletas desde P3, editar una copia y restaurar. Comprobar el gris 85 del rojo. | Alternar la fuente y el ejemplo, ampliar y cotejar cada celda con el texto resaltado. |
| [Experimentos](experimentos.md) | En el centro, comparar 255 − v con 255 − mín(255, v + 20). Restablecer recupera toda la entrada. | Solo la promoción cambia la entrada. |
| [Intensidad](intensidad.md) | Contraste, gris, rango, dos sigmoides y umbral. Cada canal suma 262 144 muestras. | Inspeccionar las barras antes y después de activar Log. |
| [Vecindades](vecindades.md) | Media y binomial de 9 × 9 con los tres bordes. Comparar el cálculo directo en dos esquinas y el centro con el filtro de dos pasadas. | Revisar los productos y el divisor en **Ver cálculo**. |
| [Geometría](geometria.md) | Identidad exacta, esquina negra en giro de 25° y correspondencia de (250, 0) con (200, 0) en la proyectiva para ambos interpoladores. | Seguir el marcador de origen y revisar los pesos. |
| [Geometría 5B](geometria-5b.md) | Escala de 4 × 6 con 12 huecos, vuelta log-polar con error medio entre 0 y 40 niveles en las referencias, RMSE de ajuste y reserva menor que 10⁻⁷ px en el ejemplo exacto. | Alternar las marcas, comparar la reconstrucción y mover un punto reservado sin cambiar H. |
| [Convolución y correlación](convolucion.md) | Comparar media y binomial con dos pasadas y comprobar el signo del relieve en el centro. | Alternar la operación sin promover el resultado y revisar el núcleo efectivo. |
| [Señales y sistemas](laboratorio-7b.md) | Cotejar 33 muestras rojas, diferencia y paridad. Verificar los periodos 100, 50 y 100 y las dos salidas del anticipo. | Mover el cursor de la gráfica al píxel y comparar la tabla de muestras con los tallos. |
| [Correlación y convolución 7C](laboratorio-7c.md) | Contrastar ambas sumas sobre un perfil rojo, el extremo periódico, cinco máximos empatados y la salida compleja inicial (1−j)/2. | Cambiar el soporte, seguir los productos con signo y sumar los subtotales del visor 2D. |
| [Suavizado y derivadas 7D](laboratorio-7d.md) | Comprobar el gris de entrada, la traza del Hessiano, gradiente (2, 1) en rampa y laplaciano −160 en escalón. | Inspeccionar los núcleos, cambiar σ, comparar orientaciones y encadenar solo el suavizado completo. |
| [Imágenes integrales 7E](laboratorio-7e.md) | Comparar la suma de dos esquinas, el centro y un rectángulo de 12 138 píxeles. Comprobar las dos matrices de 4.7.1. | Resaltar A, B, C y D, contrastar suma y media y encadenar la media de caja completa. |
| [Fourier](fourier.md) | Reconstruir el plano gris con FFT, comparar DFT y FFT en el centro de 64 × 64 del canal rojo y conservar el resultado anterior. | Seleccionar una frecuencia y comprobar el aporte de una muestra. |
| [Experimentos 8B](laboratorio-8b.md) | Verificar síntesis y continua del perfil, pulso, FFT, fuga, Parseval, recorte, matriz y dos extensiones de convolución. | Inspeccionar una mariposa, la fase indefinida y el cambio de soporte de 16 × 16 a 18 × 18. |
| [Muestreo 8C](laboratorio-8c.md) | Verificar rejilla y desfase, perfil, Nyquist, tren, líneas, copias y sinc con ventana fija. | Variar el radio y el periodo, comparar las muestras omitidas e inspeccionar el mapa de diferencias. |
| [Coseno 8D](laboratorio-8d.md) | Comparar 24 576 posiciones por método al 10 %, 26 214 en la figura 6.17 y recuperación exacta al 100 %. Recorrer las bases y los ejemplos. | Sincronizar zoom y píxel, observar los bordes de bloque y probar la promoción explícita. |
| [Wavelets 8E](laboratorio-8e.md) | Reproducir la figura 6.20, invertir los tres niveles, comparar Haar y ambas DCT al conservar 4096 posiciones y aplicar T = 9. | Alternar el último valor 10/16. Inspeccionar Hx, Hy y HH y encadenar la reconstrucción completa. |
| [Filtrado](filtrado.md) | Comparar binomial de 9 × 9 en ambos dominios, sumar las bandas y comprobar que el pasa altas ideal elimina la continua. | Alternar la referencia y revisar el signo de la ganancia y la vista de altas. |
| [Bandas 9B](laboratorio-9b.md) | Girar la máscara de ±64, revisar Gabor y sintonizar 100 Hz con dos tasas. | Comprobar que las franjas son perpendiculares a la normal, comparar componentes complejas y usar el rechazo en una cadena. |
| [Wiener 9C](laboratorio-9c.md) | Mantener la observación al cambiar de operador. Comprobar la continua, las divisiones protegidas y el error de la inversa. | Alternar semilla, vista de errores y ganancia. Encadenar solo la imagen restaurada completa. |
| [Mediana y morfología 9D](laboratorio-9d.md) | Verificar los impulsos, el RMSE y la ventana de esquina. Comparar la dilatación con el primer paso del cierre y con el borde exterior. | Inspeccionar el orden y alternar cruz y cuadrado. Encadenar la mediana y umbralizar el resultado. |
| [Membrana 9E](laboratorio-9e.md) | Contrastar energía, ganancia y residuo para λ = 1 y 1000. Revisar el impulso, Bayes y los máximos gaussianos. | Alternar la frontera en la señal, inspeccionar un píxel y la continua y encadenar solo el plano vigente. |
| [Cámara 11B](camara-11b.md) | Comprobar d = fB/Z, predecir puntos reservados, reproducir el centro de 9.4.5 y rechazar la escena plana. | Cambiar giro y distancia, inspeccionar un punto y ampliar los residuos. |
| [Registro](registro.md) | Recuperar el movimiento combinado con error de esquina inferior a 0,3 px, cobertura mayor al 90 % y RMSE final menor a un cuarto del inicial. Comprobar la traslación con Gauss–Newton. | Alternar diferencias, ampliar ×8, revisar las matrices y seguir el error por nivel. |
| [Estereoscopía](estereoscopia.md) | Exigir cobertura evaluada superior al 90 % y MAE inferior a 0,05 px en dos planos. Duplicar la base y comprobar Z. Verificar el plano único con SSD. | Revisar la columna derecha, los costes y las zonas sin correspondencia. |
| [Flujo óptico](flujo-optico.md) | Con giro y traslación, evaluar más del 75 % de la rejilla con EPE menor a 1 px. Para (4, −3) sin giro, superar el 85 % con EPE menor a 0,1 px y comprobar el vector central. Repetir con tres fotogramas y el mismo límite de EPE en cada par. | Comparar uno y tres niveles, reproducir una secuencia, activar descartes y revisar las ecuaciones de una flecha. |
| [Segmentación 13A](segmentacion.md) | Sumar las áreas de las regiones. En las figuras con σ = 20, T = 118, cuatro regiones e IoU mayor que 0,97. Sin ruido, IoU = 1 y cinco regiones con 4 vecinos. Con luz desigual, IoU menor que 0,5. | Seleccionar una región, comparar Otsu con el umbral manual y encadenar la máscara. |
| [Semillas 13B](crecimiento-regiones.md) | Con luz desigual y sin ruido, IoU = 1 con la media y τ = 30. Con σ = 10 y el píxel vecino, IoU mayor que 0,99 con τ = 25 y menor que 0,3 con τ = 30. | Añadir y quitar semillas, seguir el orden de crecimiento y encadenar la máscara. |
| [Puntos 14A](puntos.md) | Clasificar los 512 × 512 píxeles de la entrada. Con σ = 10, hallar las 14 esquinas sin sobrantes con Harris y Shi–Tomasi. Con σ = 20 deben aparecer sobrantes y desaparecer con derivada σ = 1,5. | Seleccionar una zona plana, un borde y una esquina, y comparar la nube de gradientes con λ₁ y λ₂. |
| [Bordes 14B](bordes.md) | Con σ = 10, cubrir todo el contorno con cuatro trazos y sin sobrantes. Con σ = 20 y umbral alto 20, la histéresis debe subir la cobertura de menos del 80 % a más del 99 %. | Seleccionar un borde, comparar sus vecinos con el perfil y encadenar la máscara. |
| [Rectas 14C](rectas.md) | Sin ruido, hallar los 14 lados sin sobrantes, con error medio inferior a 0,1° y 0,4 px. Al votar en todos los ángulos y separar por ventana deben sobrar más de 20 segmentos. | Seleccionar un segmento, una fila y una celda del acumulador y comprobar que se enlazan. |
| [Círculos 14D](circulos.md) | Con σ = 10, hallar las siete circunferencias sin sobrantes, con error medio inferior a 0,1 px en centro y radio. Con radio fijo, 30 debe hallar una y 33 ninguna. | Seleccionar un contorno, recorrer los radios del acumulador y comprobar el centro marcado. |
| [Regularización 15A](regularizacion.md) | Con σ = 20 y λ = 2, los dos métodos iterativos deben alcanzar la tolerancia a menos de 0,02 niveles RMS de Fourier, y el gradiente conjugado con menos iteraciones. El RMSE debe bajar a menos de la mitad. | Limitar a cinco iteraciones, comparar las curvas y revisar la ecuación de un píxel. |
| [Datos incompletos 15B](incompletos.md) | Con σ = 10 y la mitad de los píxeles perdidos, el RMSE en ellos debe ser menor que un cuarto del relleno con la media. Con bloques, el gradiente conjugado debe converger en menos de la mitad de iteraciones. | Comparar un píxel perdido con la media de sus vecinos y revisar el centro de un bloque. |
| [Bordes conservados 15C](bordes-conservados.md) | Con σ = 20, λ = 5 y δ = 5, el modelo convexo debe converger sin aumentar la energía y dejar el RMSE junto a los contornos por debajo del 60 % del de la membrana. | Comparar las conexiones de un píxel de borde con las de uno interior y cambiar de modelo. |
| [Flujo de Horn 16A](flujo-horn.md) | Con un desplazamiento (1, −0,5), α = 10 y suavizado previo 2, el gradiente conjugado debe converger con un error medio menor que el 15 % del campo nulo. | Pulsar una zona lisa y un contorno, comparar los dos métodos y abrir dos fotogramas propios. |
| [Horn multiescala 16B](flujo-multiescala.md) | Con (8, −5) px y giro de 2°, tres niveles deben dejar un error medio menor que el 6 % del campo nulo. | Comparar uno y tres niveles y abrir dos fotogramas propios. |
| [Registro proyectivo 17A](registro-proyectivo.md) | Con perspectiva de 10 % y 5 %, el modelo proyectivo debe dejar menos de 0,05 px en los puntos de control y el afín, más de 2 px. Con la textura conocida y Δx = 40, el inicio con parejas debe dejar menos de 0,05 px. | Cambiar el modelo mostrado y el inicio, quitar la perspectiva y abrir dos imágenes propias. |
| [Registro no paramétrico 17B](registro-no-parametrico.md) | Con la textura conocida, amplitud 6 y dos ondas, los demonios deben dejar menos de 0,1 px en los puntos de control y ningún pliegue. | Comparar las rejillas de los tres modelos, la escena lisa y dos imágenes propias. |
| [Panorámica 17C](panoramica.md) | Con el mural y deformación de 1 px, la corrección 17B debe dejar menos de 0,2 px en los puntos de control y la proyectiva, más de 1 px. | Quitar la deformación, reducir la zona común, abrir fotos propias y guardar el resultado. |
| [Clases por histograma 18A](clases-histograma.md) | Con ruido 12 y cuatro clases, la mezcla debe superar un IoU medio de 0,9 y Otsu quedar por debajo de 0,5. El BIC debe elegir cuatro clases. | Cambiar el método mostrado, el número de clases y el ruido del fondo, y abrir una fotografía. |
| [Corte mínimo 18B](corte-minimo.md) | Con ruido 12 y λ = 2, el corte debe superar un IoU medio de 0,99 con menos energía que ICM. | Subir el ruido a 20 con los parámetros verdaderos, cambiar λ y los vecinos, y abrir una fotografía. |
| [Unión de regiones 18C](union-regiones.md) | Con ruido 20 la unión por energía debe encontrar las siete regiones y superar un IoU medio de 0,99. | Cambiar λ, k y el ruido, comparar los cuatro métodos y abrir una fotografía. |
| [Reconocimiento de figuras 19A](figuras.md) | Con los valores iniciales las medidas sin efecto del giro deben superar 95 % en prueba y el área y la caja quedar por debajo de 80 %. | Cambiar las medidas, la unidad, el giro y el ruido, y abrir un dibujo con figuras. |
| [Figuras desconocidas 19B](desconocidas.md) | Con los valores iniciales los vecinos deben rechazar más de 60 de las 72 desconocidas y nombrar bien al menos 65 conocidas. | Cambiar las medidas, el número de vecinos y la pérdida admitida, y abrir un dibujo con figuras. |
| [Dígitos manuscritos 20A](digitos.md) | Con 1000 muestras los vecinos deben superar 95 % en prueba y los centros quedar por debajo de 90 %. | Cambiar las muestras y el método, desplazar la prueba y dibujar varios dígitos. |
| [Perceptrón 20B](perceptron.md) | Con los valores iniciales el gradiente debe diferir menos de 10⁻⁸ del numérico y la red superar 92 % en prueba. | Cambiar las neuronas, el paso y las muestras desplazadas, mover la prueba y dibujar varios dígitos. |
| [Red convolucional 20C](convolucional.md) | Con los valores iniciales la red debe superar 93 % en prueba, también con una columna de desplazamiento. | Cambiar los filtros y el ancho del máximo, mover la prueba, mirar las respuestas y dibujar varios dígitos. |
| [Rostros sintéticos 21A](rostros.md) | Alinear por ojos y boca debe rechazar menos parejas correctas que alinear por ojos, y esto menos que no alinear. Con puntos exactos los dos errores deben quedar por debajo de 3 %. | Cambiar el error de los puntos, la luz, la corrección y el umbral, y seleccionar varios rostros. |
| [Galería 21B](galeria.md) | Con puntos exactos y las caras propias ponderadas, la primera persona debe ser siempre la correcta y se deben aceptar como mucho 6 de las 60 consultas ausentes. | Cambiar los inscritos, sus fotos, las caras propias y el umbral, y seleccionar consultas de cada color. |
| [Fotografías 21C](fotos-reales.md) | Sin carpeta debe pedirla y no calcular. Con las 276 personas de MUCT, mover cada foto 2 px debe duplicar los rechazos sin alinear y no cambiar los otros dos métodos. | Elegir la carpeta, cambiar el movimiento, el error, la luz y el umbral, y seleccionar varias fotos. No compartir capturas. |
| [Red que compara rostros 21D](red-rostros.md) | Con 80 dibujos la red debe rechazar menos de la mitad de las parejas correctas que rechaza el recorte completo. Los gradientes deben coincidir con los numéricos. | Cambiar las salidas, la capa oculta, el margen y el umbral, y pasar a las fotos de MUCT. No compartir capturas de las fotos. |

La [cadena numérica](../tests/test_validation.py) comprueba además una entrada
de 641 columnas. Un impulso que queda entre centros de la vista previa
debe contribuir al filtrado. Se comprueban los empates de interpolación
con resultados calculados a mano. Las [pruebas del ejecutor](../tests/test_worker.py)
verifican actividad del bucle de Qt, cancelación, descarte de respuestas
tardías, recuperación tras errores y cierre con tareas pendientes o activas.

## Medir el límite de carga

Ejecuta este control local por separado con memoria disponible. Crea dos
PNG temporales y puede ocupar varios cientos de MiB por proceso.

```sh
python -B -m validation.memory
```

Una matriz RGB de 4000 × 4000 ocupa 48 000 000 bytes. El [control](../validation/memory.py)
abre esa imagen, aplica el negativo y promueve el resultado. Una segunda
imagen de 4001 × 4000 debe rechazarse sin perder la cadena. Después verifica
la restauración y la salida normal del proceso al cerrar la ventana.

El máximo de memoria residente (RSS) se mide por proceso con
`getrusage(RUSAGE_SELF)`. El principal incluye la creación de los PNG.
El hijo informa antes de cerrar. Los picos pueden ocurrir en momentos
distintos y no deben sumarse como si fueran simultáneos. Esta medición
solo cubre el flujo descrito. Conserva el límite de 16 millones de píxeles
hasta evaluar otros tamaños, operaciones y equipos.

## Antes de publicar

- Revisar las pruebas y CodeQL del commit que se va a integrar.
- Conservar fuera del repositorio la referencia, sus derivados y los registros
  locales según la [política de seguridad](../SECURITY.md).
- Registrar las comprobaciones manuales pendientes. La ejecución sin pantalla
  no evalúa la legibilidad ni sustituye la revisión interactiva.
- Verificar la revisión aprobada en `main` antes de crear una etiqueta.
  Estos comandos no publican versiones.
