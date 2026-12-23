# Cámara 11B · Del punto en la escena al píxel

¿Qué píxel recibe la luz de un punto situado a 3,5 m? Esta primera entrega
de 11B desarrolla los apartados 9.1 a 9.3 de los apuntes de Félix Calderón
(pp. 181–184) con el [motor de cámara](../image_processing/operations/camera.py).
Se trabaja con números pequeños desde Python. El visor interactivo llega en
una [entrega posterior](#entregas-de-11b).

## Convenciones

| Magnitud | Unidad y sentido |
| --- | --- |
| Ejes de la cámara | X hacia la derecha, Y hacia abajo y Z hacia la escena, como en la imagen |
| Focal física y sensor | Milímetros |
| Escena y centro C | Una misma unidad para ambos. Aquí, milímetros |
| Imagen | Píxeles, con centros en posiciones enteras |

**Notación de Calderón.** Las páginas 181–184 llaman (px, py) y después
(x₀, y₀) al punto principal (cx, cy), y f mx = αx y f my = αy a las focales
en píxeles. Allí mx es el número de píxeles por unidad de longitud, es decir,
1/p. Aquí p y q son el ancho y el alto de una celda. En la página 182 el mapeo
con punto principal imprime fX/Z en ambas componentes. La segunda es fY/Z,
como muestra la matriz que le sigue.

## Pinhole

**9.1.** El centro de la cámara es el origen y el plano de imagen está en
Z = f, delante del centro. El rayo que une el centro con (X, Y, Z) forma
con el eje óptico dos triángulos semejantes. Sus catetos cumplen x/f = X/Z
e y/f = Y/Z, así que

$$
x=f\,\frac{X}{Z}, \qquad y=f\,\frac{Y}{Z}.
$$

Con f = 7 mm, el punto (500, −250, 3500) mm llega a (1, −0,5) mm. A 7000 mm
la imagen mide la mitad. La división es lineal en coordenadas homogéneas

$$
\begin{pmatrix}fX\\fY\\Z\end{pmatrix}=
\begin{pmatrix}f&0&0&0\\0&f&0&0\\0&0&1&0\end{pmatrix}
\begin{pmatrix}X\\Y\\Z\\1\end{pmatrix}.
$$

- **Z = 0.** El rayo es paralelo al plano de imagen y nunca lo corta. El motor
  devuelve `None`. No se sustituye Z por un valor pequeño.
- **Z < 0.** La fórmula da la misma imagen que el punto opuesto del rayo.
  Una cámara real no lo ve. `project` conserva el signo de la profundidad
  para distinguirlos.

**Enlace con la disparidad.** Dos cámaras iguales con centros en (0, 0, 0)
y (B, 0, 0) ven el punto en x₁ = fX/Z y x₂ = f(X − B)/Z. Las filas coinciden.
La diferencia es d = x₁ − x₂ = fB/Z y al despejar se obtiene Z = fB/d, la
expresión de [estereoscopía](estereoscopia.md#triangulación-y-evaluación).
Con f = 700 px y B = 60 mm, 3,5 m dan 12 px y 10,5 m dan 4 px.

## Sensor CCD

**9.2.** El sensor divide un área de W × H mm en N × M celdas. Cada una mide
p = W/N por q = H/M. Dividir entre ese tamaño convierte milímetros en
píxeles. Al sumar el punto principal (cx, cy), donde el eje óptico corta
la imagen, el origen pasa a la esquina superior izquierda.

$$
K=\begin{pmatrix}f/p&s&c_x\\0&f/q&c_y\\0&0&1\end{pmatrix}
$$

El sesgo s es cero si los ejes de la rejilla son perpendiculares. Con píxeles
rectangulares, las dos focales en píxeles son distintas. Si no se indica un
punto principal se usa ((N−1)/2, (M−1)/2).

**Discretización.** La celda i reúne la luz de [i − 0,5, i + 0,5) y entrega
una sola muestra. El índice es ⌊x + 0,5⌋ y fuera del sensor no hay muestra.
La posición dentro de la celda se pierde, con un error de hasta medio píxel.
A profundidad Z, ese medio píxel equivale a Z/(2f) en la escena, con f en
píxeles. A 3500 mm y 700 px son 2,5 mm.

Un sensor de 6,4 × 4,8 mm con 640 × 480 celdas tiene píxeles de 0,01 mm.
La focal de 7 mm equivale a 700 px. Con punto principal (320, 240), el punto
(500, −250, 3500) cae en (420, 190).

## Cámara proyectiva

**9.3.** Si la cámara está en C y las filas de R son sus ejes expresados en
el mundo, primero se resta C y después se gira.

$$
P=K R\,[\,I\mid -C\,], \qquad (x,y,w)^T=P\,(X,Y,Z,T)^T
$$

El píxel es (x/w, y/w).

1. **Escala.** Para k ≠ 0, kP da (kx, ky, kw) y el cociente es el mismo. P
   tiene doce coeficientes y once grados de libertad. Lo mismo ocurre al
   multiplicar la columna del punto.
2. **Profundidad.** Con M las tres primeras columnas de P y m₃ su última
   fila, la distancia con signo sobre el eje óptico es
   signo(det M) w / (T‖m₃‖). El signo del determinante compensa una k negativa.
   Si M es singular, como en una cámara afín, no se define esta profundidad.
3. **Puntos en el infinito.** Con T = 0, (X, Y, Z, 0) es una dirección. Su
   imagen es el punto de fuga de todas las rectas paralelas a ella. C no
   interviene. Las tres primeras columnas de P son los puntos de fuga de los
   ejes del mundo y la cuarta es la imagen de su origen.
4. **Imagen en el infinito.** w = 0 describe el plano paralelo al sensor que
   pasa por C. Sus puntos no tienen píxel finito. En C se anulan las tres
   componentes. La siguiente entrega usa esa propiedad para recuperarlo.
5. **Planos de los ejes.** La primera fila p₁ define el plano p₁ · X = 0, que
   contiene C y los puntos con x = 0. La segunda hace lo mismo con y = 0.
   La tercera define el plano principal del punto anterior.
6. **Punto y eje principales.** El eje óptico corta la imagen en M m₃, que
   se divide entre su tercera componente. Su dirección hacia la escena es
   det(M) m₃. El determinante mantiene el sentido aunque P cambie de signo.
   `principal_point` y `principal_axis` devuelven ambos.
7. **Plano de la escena.** En Z = 0 la tercera columna desaparece y queda
   una [homografía](geometria-5b.md#homografía-por-puntos) de 3 × 3.

**Con la matriz de Calderón.** Para la P impresa en la página 185, M m₃ da
(300,0001, 199,9999). Coincide con la última columna de la K de la página 186
sin necesidad de factorizar. El eje principal es (0,7071, −0,3536, 0,6124).

**Punto de fuga a mano.** Sobre (0, 0, 1000) + t(1, 0, 1), con la cámara
anterior, x = 320 + 700t/(1000 + t). La dirección (1, 0, 1, 0) da 1020.
La diferencia es 700 000/(1000 + t), que vale 700, 350 y 1 px para t = 0,
1000 y 699 000.

## Decisiones numéricas

- Los productos y sumas usan escalares en doble precisión. Una suma se
  considera nula si no supera 10⁻¹² veces su mayor término. Así w = 0 no
  depende del redondeo ni de la escala de P.
- P se ajusta con una potencia de dos antes de multiplicar. Se admiten escalas
  de 10⁻²⁰⁰ a 10²⁰⁰ en las pruebas.
- R se acepta si RRᵀ difiere de la identidad en 10⁻⁹ como máximo y
  det R > 0. Se rechazan matrices nulas, valores no finitos y la columna
  (0, 0, 0, 0).
- El píxel continuo se conserva hasta pedir el índice del sensor.

## Repetir el experimento

Desde la raíz del repositorio y con el entorno activado:

```python
from image_processing.operations.camera import (
    Sensor, compose, intrinsics, pinhole, pixel_index, project,
)
from image_processing.operations.matrix import IDENTITY

sensor = Sensor(640, 480, 6.4, 4.8)
k = intrinsics(7, sensor, (320, 240))
p = compose(k, IDENTITY, (0, 0, 0))
print(pinhole(7, (510, -250, 3500)))          # (1.02, -0.5) mm
a = project(p, (510, -250, 3500))
print(a.pixel, a.depth)                       # (422, 190) px y 3500 mm
print(pixel_index(sensor, a.pixel))           # (422, 190)
print(project(p, (1, 0, 1, 0)).pixel)         # fuga en (1020, 240)
print(project(p, (510, -250, 0)).pixel)       # None
```

Los decimales finales pueden variar por redondeo. Cambia Z a 7000, sustituye
P por −3P y desplaza C a (60, 0, 0). Predice cada píxel antes de ejecutar.

```sh
python -B -m unittest tests.test_camera -v
```

Las [pruebas](../tests/test_camera.py) exigen 10⁻⁹ px en los casos calculados
a mano, salvo la profundidad reescalada, con 10⁻⁸ mm.

## Entregas de 11B

| Entrega | Apartados | Contenido |
| --- | --- | --- |
| 1 · Modelo | 9.1–9.3 | Pinhole, sensor CCD y propiedades de P. Es esta guía. |
| 2 · Centro y RQ | 9.4.1–9.4.3 | Centro como espacio nulo de P, RQ por rotaciones y matriz de la página 185. |
| 3 · Estimación | 9.4, 9.4.4 y 9.4.5 | Sistema 3D–2D normalizado, degeneraciones, puntos reservados y ejemplo de la página 187. |
| 4 · Visor | 9.1–9.4.5 | Diálogo PyQt6 con escena sintética, correspondencias y recorrido de validación. |
