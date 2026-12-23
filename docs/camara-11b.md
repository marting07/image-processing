# Cámara 11B · Del punto en la escena al píxel

¿Qué píxel recibe la luz de un punto situado a 3,5 m? Las cuatro
entregas de 11B desarrollan los apartados 9.1 a 9.4.5 de los apuntes de Félix Calderón
(pp. 181–188) con el [motor de cámara](../image_processing/operations/camera.py).
Puedes recorrerlos en el [visor](#visor) o con números pequeños desde Python.

## Visor

Abre cualquier imagen o patrón y pulsa **Cámara** (Ctrl+M). El diálogo usa
escenas propias, así que no lee ni modifica la imagen de la sesión.

### Modelo proyectivo

Un cubo de 1 m se proyecta en un sensor de 6,4 × 4,8 mm y 640 × 480 píxeles.
El panel muestra K, P, los puntos de fuga de los ejes del cubo, la
profundidad de su centro y la disparidad fB/Z.

1. Con f = 7 mm, Z = 3500 mm y base de 60 mm la disparidad es 12 px. Dobla la
   distancia. El cubo se reduce y la disparidad pasa a 6 px.
2. Pon el giro en 0°. Solo convergen las aristas paralelas al eje Z, en el
   punto principal. Los ejes X e Y tienen su fuga en el infinito.
3. Cambia el giro a 30° y observa cómo las fugas de X y Z dejan el infinito
   o el centro. La fuga de Y sigue en el infinito.

### Calibración 3D–2D

Los círculos son píxeles observados y las aspas rojas, las predicciones de la
P estimada. Los amarillos son puntos reservados que no entran en el ajuste.
El ruido es gaussiano con semilla fija, así que cada combinación se repite.
Haz clic en un círculo para ver su punto de escena y su error.

1. Con **Cubo de 27 puntos**, pon el ruido en 0 y después en 0,5 px. Compara
   el RMSE de ajuste con el de reserva. **Ampliar residuos ×20** dibuja cada
   error veinte veces más largo.
2. Elige **Un plano (degenerado)**. El diálogo rechaza la escena.
3. Elige **Apuntes 9.4.5** con ruido 0. Aparecen C = (1000,0007, 2000,002,
   1500,0003) y los seis puntos de ajuste detrás de la cámara.
4. Sube el ruido a 0,5 px en el mismo ejemplo. Con solo seis puntos de ajuste
   y un objeto pequeño respecto de su distancia, C y K cambian mucho aunque
   el RMSE de ajuste siga siendo pequeño. Los dos puntos reservados lo delatan.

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
   componentes. El [centro](#centro-de-la-cámara) se recupera con esa propiedad.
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

## Centro de la cámara

**9.4.1.** El centro C es el punto que no tiene imagen: P C = (0, 0, 0). Con
P de rango tres, la solución es única salvo escala y es el vector singular
derecho del menor valor singular. `camera_center` reutiliza las
[rotaciones de Jacobi](../image_processing/operations/nullspace.py) de 5B.

La cuarta columna de P suele ser miles de veces mayor que las otras. Antes
de resolver se divide cada columna entre su norma (P D, con D diagonal) y se
recupera C = D v. Si M es regular, se divide entre T y queda (X, Y, Z, 1). Si
es singular, el centro está en el infinito y queda (X, Y, Z, 0), con signo
arbitrario. Si el tercer valor singular es menor que 10⁻¹⁰ veces el mayor,
P no tiene rango tres y se rechaza.

## Descomposición RQ

**9.4.2.** Como M = K R, con K triangular superior y R ortogonal, basta
encontrar tres giros que anulen los elementos bajo la diagonal:
M Rx Ry Rz = K y, por tanto, R = Rzᵀ Ryᵀ Rxᵀ. Cada paso parte de la matriz
que dejó el anterior, aquí llamada A, y usa n = √(a² + b²).

| Giro | Anula | c | s |
| --- | --- | --- | --- |
| Rx | A₃₂ | A₃₃/n | −A₃₂/n |
| Ry | A₃₁ | A₃₃/n | A₃₁/n |
| Rz | A₂₁ | A₂₂/n | −A₂₁/n |

$$
R_x=\begin{pmatrix}1&0&0\\0&c&-s\\0&s&c\end{pmatrix},\quad
R_y=\begin{pmatrix}c&0&s\\0&1&0\\-s&0&c\end{pmatrix},\quad
R_z=\begin{pmatrix}c&-s&0\\s&c&0\\0&0&1\end{pmatrix}
$$

Si a y b son cero, ese giro es la identidad. Las tres diagonales de K quedan
positivas cuando det M > 0. P y −P son la misma cámara, así que `decompose`
cambia el signo de P si hace falta. Así R es una rotación, con det R = 1, y
K se normaliza con K₃₃ = 1. `rq` rechaza matrices singulares o con
determinante negativo.

**Diferencias con la página 185.**

- La tercera matriz aparece como Rx y con entradas cy y 1. Corresponde a Rz,
  con cz en las dos primeras posiciones de la diagonal y 1 en la tercera.
- La tabla de arriba toma sy = +A₃₁/n. Con el signo negativo impreso, el
  elemento (3, 1) no se anula para la Ry de la misma página.
- Las expresiones impresas de cz y sz dan K₂₂ = −n. Se cambian ambos signos
  para que la diagonal sea positiva.
- La matriz M impresa en el ejemplo es la transpuesta de las tres primeras
  columnas de P. El cálculo usa las columnas de P.

## Ejemplo de la página 185

**9.4.3.** Con las seis cifras impresas de P se obtiene

| Magnitud | Calculado | Impreso |
| --- | --- | --- |
| C | (1000,0007, 2000,0020, 1500,0003) | (1000, 2000, 1500) en la p. 186 |
| K, primera fila | 468,1648, 91,2251, 300,0001 | 468,1648, 91,2251, 300,0001 |
| K, segunda fila | 0, 427,2010, 199,9999 | 0, 427,201, 199,9999 |
| R, primera fila | 0,4138, 0,9091, 0,0471 | 0,4138, 0,9091, 0,0471 |

El mayor residuo |K R − M| es menor que 10⁻¹⁰. Las desviaciones de C respecto
de los enteros vienen del redondeo de P.

```python
from image_processing.operations.camera import camera_center, decompose

p = ((353.553, 339.645, 277.744, -1.44946e6),
     (-103.528, 23.3212, 459.607, -632525),
     (0.707107, -0.353553, 0.612372, -918.559))
print(camera_center(p))   # (1000.0007, 2000.0020, 1500.0003, 1.0)
result = decompose(p)
print(result.k)           # K con K33 = 1
print(result.rotation)    # R
```

## Estimación desde puntos 3D–2D

**9.4.** Calibrar es recuperar K, R y C a partir de puntos de la escena y sus
píxeles. Primero se estima P y después `decompose` la separa.

**9.4.4.** Cada par exige que (x, y, 1) y P Q sean paralelos. Con Pᵢ las filas
de P y Q = (X, Y, Z, 1), el producto vectorial nulo deja dos ecuaciones
independientes

$$
\begin{pmatrix}0&-Q^T&y\,Q^T\\Q^T&0&-x\,Q^T\end{pmatrix}
\begin{pmatrix}P_1\\P_2\\P_3\end{pmatrix}=0.
$$

P tiene once grados de libertad y cada par aporta dos ecuaciones, así que se
piden al menos seis. La solución es el vector singular derecho mínimo.

1. **Normalización.** Se centran escena e imagen y se escalan a distancia media
   √3 y √2. Al terminar, P = T⁻¹ P̂ U. Sin esto, coordenadas lejanas o unidades
   pequeñas degradan el sistema.
2. **Planitud.** Si la escena centrada tiene un valor singular menor que 10⁻⁶
   veces el mayor, se rechaza. Con ruido, el sistema plano tendría una solución
   única sin sentido.
3. **Rango.** Si los dos menores valores singulares del sistema difieren menos
   de 10⁻¹⁰ veces el mayor, no hay una cámara única. Ocurre, por ejemplo, con
   cuatro puntos en un plano y dos en una recta que pasa por el centro.
4. **Escala y signo.** P se entrega con ‖m₃‖ = 1 y det M > 0, de modo que w es
   la profundidad. `behind` cuenta los puntos con profundidad negativa. Una
   cámara real no los vería.
5. **Error.** `camera_rmse` deshomogeneiza y mide píxeles. Evaluarlo en puntos
   que no entraron en el ajuste mide la predicción.

**Diferencia con la página 186.** El producto vectorial impreso repite la
segunda componente en la tercera. La tercera es x P₂Q − y P₁Q. Es combinación
de las otras dos y por eso no se usa. La matriz de la página 187 es correcta.

## Ejemplo de la página 187

**9.4.5.** Los ocho vértices de un cubo de 100 unidades y sus ocho píxeles dan

| Magnitud | Calculado | Impreso |
| --- | --- | --- |
| C | (1000,0007, 2000,0020, 1500,0003) | (1000,0007, 2000,002, 1500,0003) |
| K | La de la página 185 | 468,1648, 91,2251, 300,0001 y 427,201, 199,9999 |
| R | La de la página 185 | Coincide a cuatro decimales |

El RMSE de reproyección es menor que 10⁻⁶ px. Al ajustar con seis vértices,
los otros dos se predicen con menos de 10⁻⁵ px. La P impresa en la página 188
es la calculada salvo escala.

Con esta K y esta R, los ocho vértices quedan detrás del plano principal
(`behind` vale 8). El ejemplo es válido como álgebra proyectiva, pero no
describe una escena que la cámara pueda ver.

```python
from image_processing.operations.camera import decompose
from image_processing.operations.camera_fit import camera_rmse, estimate_camera
from tests.test_camera_fit import IMAGE, SCENE

fit = estimate_camera(SCENE[:6], IMAGE[:6])
print(camera_rmse(fit.camera, SCENE[6:], IMAGE[6:]))   # menor que 1e-5 px
print(decompose(fit.camera).center)                    # (1000.0007, 2000.0020, 1500.0003)
print(fit.behind)                                      # 6
```

```sh
python -B -m unittest tests.test_camera_fit -v
```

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
a mano, salvo la profundidad reescalada, con 10⁻⁸ mm. El ejemplo de la
página 185 usa las tolerancias propias de sus cifras: 0,02 en C, 0,002 en K
y 0,0001 en R.

## Entregas de 11B

| Entrega | Apartados | Contenido |
| --- | --- | --- |
| 1 · Modelo | 9.1–9.3 | Pinhole, sensor CCD y propiedades de P. En esta guía. |
| 2 · Centro y RQ | 9.4.1–9.4.3 | Centro como espacio nulo de P, RQ por rotaciones y matriz de la página 185. En esta guía. |
| 3 · Estimación | 9.4, 9.4.4 y 9.4.5 | Sistema 3D–2D normalizado, degeneraciones, puntos reservados y ejemplo de la página 187. En esta guía. |
| 4 · Visor | 9.1–9.4.5 | Diálogo PyQt6 con escena sintética, correspondencias y recorrido de validación. En esta guía. |
