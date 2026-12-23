# Etapa 11 · Estereoscopía, disparidad y profundidad

La pregunta es cuánto se desplaza un punto entre dos cámaras. En un par
estéreo rectificado horizontalmente lo buscamos en la misma fila. El
desplazamiento horizontal es la **disparidad**. Con la calibración del par
podemos convertirla en profundidad sobre el eje óptico de la cámara.

## Práctica con Lena

1. Abre [Lena local](../README.md#ejecutar-el-laboratorio) u **Ondas RGB**
   de 512 × 512 y pulsa **Estéreo**. En el visor la imagen izquierda es
   el original. En **Experimentos** se usa la entrada activa. Cada plano
   RGB se convierte a gris por promedio.
2. **Dos planos** usa la fotografía como textura de una escena simulada.
   La elipse central se desplaza 12 px y el fondo 4 px. Las distancias
   representan esta geometría artificial. Una fotografía aislada no
   proporciona una medición estéreo de los objetos que aparecen en ella.
3. Haz clic en un punto interior de la elipse y después en el fondo.
   Comprueba que el marcador derecho se mueve hacia la izquierda en la
   misma fila. **Ver costes y cálculo de Z…** desglosa los candidatos de
   la ventana, el mínimo y la comprobación en sentido inverso. Acerca
   la imagen con la rueda para ver la ventana alrededor del centro.
4. Activa **Ver disparidad conocida**. Compara el contorno con el mapa
   estimado. Las zonas ocultas, los bordes y las ventanas que mezclan
   distancias dificultan la correspondencia. La profundidad siempre se
   calcula con la estimación.
5. Mantén las imágenes fijas. Cambia la base simulada de 60 a 120 mm.
   La escala métrica se duplica. El mapa de disparidad se conserva y
   los colores de profundidad siguen siendo relativos a sus extremos.
   Vuelve a 60 mm. Cambia a **Rampa**, elige SSD y pulsa **Calcular**.
   Compara ventanas de 3 × 3 y 15 × 15 cerca de una transición.
6. Prueba **Plano único** con desplazamiento 0. Un punto puede tener
   correspondencia válida y carecer de profundidad finita. Reduce luego
   el máximo de búsqueda por debajo del desplazamiento simulado de 12 px
   para observar qué sucede cuando se excluye la solución correcta.
7. **Volver** conserva el estado del laboratorio. Desde Experimentos,
   **Usar disparidad en gris como entrada** encadena la vista estimada de
   8 bits, con sus descartes en negro. Solo está disponible sobre la
   imagen completa, con alguna coincidencia válida y la estimación visible.

## Dos capturas propias

Abre primero la izquierda y usa **Abrir derecha…** para la segunda.
Se admiten PNG, JPEG o [PPM P3](representacion.md) de igual ancho y alto, con al menos 32 píxeles por eje.
Si un eje supera 512 píxeles, se recorta el centro de ambas imágenes en
las mismas coordenadas, sin cambiar la escala.

Las cámaras deben compartir la geometría rectificada, con igual focal en
píxeles y puntos principales coincidentes. Para cada correspondencia, la
columna derecha debe ser menor o igual que la izquierda. La rectificación
y la calibración de las cámaras se realizan fuera del laboratorio. El
[registro afín](registro.md) global no sustituye la rectificación estéreo.

La profundidad de un par externo empieza desactivada. Para obtener metros,
activa **Usar mi calibración** y ajusta la focal horizontal en píxeles de la
imagen rectificada y la distancia entre los centros de las cámaras en
milímetros. Los valores iniciales son de ejemplo. La interfaz no comprueba
que la calibración corresponda al equipo.

## Correspondencia por bloques

Para cada píxel izquierdo (x, y), el centro derecho es (x − d, y). Se
buscan disparidades enteras desde cero hasta el máximo incluido, limitado
a 64 px y al ancho menos el lado de la ventana. Se admiten ventanas de
lado impar entre 3 y 15. Con (i, j) recorriendo la ventana centrada,

```text
Δ(i,j,d) = L[y+j, x+i] − R[y+j, x+i−d]
SAD(d)   = Σ |Δ(i,j,d)|
SSD(d)   = Σ Δ(i,j,d)²
```

El [motor](../image_processing/operations/disparity.py) suma las diferencias
absolutas o cuadráticas con enteros de Python. Mantiene sumas verticales
por columna y disparidad, y agrega cada fila con una ventana deslizante.
Cada coste participa en dos búsquedas, una por centro izquierdo y otra
por centro derecho. El [inspector](../image_processing/app/stereo_detail.py)
repite la suma directa solo para el punto elegido.

- **Borde** indica que no caben al menos dos ventanas candidatas completas.
- **Empate** indica que varias disparidades alcanzan el mínimo izquierdo.
- **Sin retorno** indica que la búsqueda derecha carece de mínimo único
  con soporte suficiente o conduce a otro píxel.
- Se acepta el mínimo único si el regreso coincide exactamente. Esta
  comprobación puede aceptar coincidencias falsas en texturas repetidas.
  La falta de textura, las oclusiones y los cambios de iluminación también
  afectan al resultado.

### Un cálculo a mano

Repite tres veces la fila izquierda [0, 1, 2, 3, 4, 5, 6] y la derecha
[2, 3, 4, 5, 6, 5, 6]. Para (3, 1), ventana 3 × 3 y máximo 2, la fila
izquierda del bloque es [2, 3, 4]. Las candidatas derechas son [4, 5, 6],
[3, 4, 5] y [2, 3, 4]. Los costes SAD son 18, 9 y 0. Los SSD son 36, 9 y 0.
El mínimo está en d = 2 y desde x derecha = 1 se regresa a x izquierda = 3.
La [prueba del límite de búsqueda](../tests/test_disparity.py) usa este par.

## Triangulación y evaluación

La semejanza de triángulos para este par rectificado da

```text
d = x izquierda − x derecha
Z [m] = f [px] × B [mm] / (1000 × d [px])
```

Con f = 700 px, B = 60 mm y d = 12 px se obtienen 3,5 m. Con 4 px son
10,5 m. A pequeña disparidad, un cambio de un píxel produce un cambio
grande en Z. La [triangulación](../image_processing/operations/depth.py)
guarda metros en doble precisión. El descarte (−1) y la disparidad cero
producen NaN. En disparidad se distinguen ambos casos, con negro para
descartes y azul para cero.

En la vista de disparidad, los niveles 1 a 255 representan de cero al
máximo de búsqueda. La vista conocida usa la misma escala y satura por
encima del máximo. En profundidad, el amarillo marca la Z finita menor y
el azul la mayor. Si hay una sola profundidad, se muestra en amarillo.
El negro marca ausencia de Z finita. Los cálculos usan los valores originales.

El [simulador](../image_processing/operations/stereo_pair.py) proyecta cada
fila. Si varios puntos llegan a la misma columna, gana la disparidad mayor.
Las muestras perdidas se marcan en la referencia y los huecos derechos se
rellenan de negro. Para un desplazamiento s, el plano único usa s, la
elipse usa s sobre fondo ⌊s/3⌋ y la rampa varía de ⌊s/3⌋ a s por fila.

El error absoluto medio (MAE) compara la disparidad estimada con la
conocida solo donde ambas existen. **Evaluados** muestra ese conteo
frente al total visible en la simulación. **Válidas** cuenta sobre toda la
imagen las coincidencias que pasaron el filtro de regreso. Conviene revisar
ambas coberturas además del error. Las [pruebas de integración](../tests/test_stereo_window.py)
verifican que ocultar la referencia conocida conserve la misma estimación.

## Lecturas

La [clase de estereoscopía de la Universidad de Columbia Británica](https://www.cs.ubc.ca/~lsigal/425_2020W1/Lecture23.pdf)
desarrolla la geometría rectificada. El [estudio de Scharstein y Szeliski](https://vision.middlebury.edu/stereo/taxonomy-IJCV.pdf)
describe los costes, la agregación por ventanas y la evaluación de correspondencias densas.
