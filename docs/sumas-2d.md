# Etapa 7C · De una secuencia a una imagen

Desde la raíz, ejecuta los [cuatro controles](../tests/test_plane_sums.py).
Para repetir uno solo, añade `.PlaneSumsTests.nombre_de_la_prueba` al módulo.

```sh
python -B -m unittest tests.test_plane_sums -v
```

Usamos índices desde cero, fila hacia abajo y columna hacia la derecha.
En el [motor 2D](../image_processing/operations/convolution.py), la imagen
se lee como `I[r,c]` y el inspector recibe primero la columna en
`pixel_terms(I, c, r, ...)`. E es la imagen extendida. Las sumas de estos
ejemplos son enteros exactos de Python y se comparan por igualdad.
El resultado visible de `apply_kernel` conserva las dimensiones de I.
Divide la suma por D, agrega B, redondea los medios hacia arriba y satura
a 0–255. Por defecto usamos D = 1 y B = 0.

<a id="s413"></a>
## 4.1.3 · ¿Por qué se invierte la plantilla sobre un impulso?

En la notación de los apuntes, toma como primera señal la plantilla K y
como segunda la imagen E. Para pesos reales centrados, los índices i, j
van de −1 a 1. El rezago (r,c) sitúa el centro de la plantilla en la imagen.

```text
R[r,c] = Σᵢ Σⱼ K[i,j] E[r+i,c+j]
```

Genera **Impulso** de 5 × 5 y usa **Asimétrico**, **Ceros**, D = 45 y B = 0
en [Experimentos](convolucion.md#prueba-con-un-impulso). La única muestra
no nula es 180 en [2,2]. Solo contribuye K[2−r,2−c] cuando ese índice
pertenece a la plantilla. Al avanzar en ambos ejes se recorren los pesos
en sentido inverso. En [1,1], **Ver cálculo** muestra 180 × 9 = 1620 en
correlación y 180 × 1 = 180 en convolución.

```text
K escrita      Correlación central    Convolución central
1 2 3            36 32 28                4  8 12
4 5 6            24 20 16               16 20 24
7 8 9            12  8  4               28 32 36
```

`test_template_lags` comprueba ambos bloques y los productos previos a dividir.

<a id="s43plano"></a>
## 4.3 · Del soporte completo a las columnas visibles

En `test_full_rows_and_centered_plane`, la imagen tiene filas (0,200,10,0)
y (7,0,0,3). Escribe h = (2,1,−1) en la fila central de K, con ceros en
las otras dos filas y extensión de ceros. Solo interviene la fila actual x.
El peso h[k] ocupa el desplazamiento horizontal k−1.

```text
Convolución  Σₖ h[k] x[c+1−k]   → n = c+1
Correlación  Σₖ h[k] x[c−1+k]   → n = c−1
```

El [motor 1D](../image_processing/operations/sequence_filter.py) devuelve
seis posiciones en modo `full`. En convolución comienza en n = 0 y en
correlación en n = −2. Por tanto, en ambos arreglos la columna c se lee
en la posición c+1. La segunda fila permite verificar el descarte de
extremos no nulos. Para la primera se obtiene lo siguiente.

| Suma | Soporte completo | Sumas del inspector | Imagen visible |
| --- | --- | --- | --- |
| Convolución | 0, 400, 220, −190, −10, 0 | 400, 220, −190, −10 | 255, 220, 0, 0 |
| Correlación | 0, −200, 190, 410, 20, 0 | −200, 190, 410, 20 | 0, 190, 255, 20 |

La prueba compara primero las cuatro sumas por fila con `full[1:-1]`.
Después verifica la saturación. El panel 2D opera con pesos reales enteros
y centros dentro de la imagen. El soporte completo se estudia aquí en 1D.

<a id="s44"></a>
## 4.4 · Nueve productos con signo

Convolucionar da S[r,c] = Σᵢ Σⱼ K[i,j] E[r−i,c−j]. Sustituir (i,j) por
(−i,−j) permite leer la ventana de arriba abajo y de izquierda a derecha
con K girado 180°. Con borde de ceros, cada posición exterior aporta cero,
igual que omitirla en el algoritmo 1. En [1,1] usa D = 2 y B = 128.

```text
I        K escrita     K efectiva     Productos
1 2 3    −1  2 −3      −9  8 −7       −9  16 −21
4 5 6     4 −5  6       6 −5  4       24 −25  24
7 8 9    −7  8 −9      −3  2 −1      −21  16  −9
```

Las filas suman −14, 23 y −14. La suma es −5, el valor desplazado
es 125,5 y la salida es 126. `test_nine_signed_products` verifica cada
producto, el total y el píxel final.

<a id="s45"></a>
## 4.5 · Una pasada por filas y otra por columnas

Al sustituir K[i,j] = a[i] b[j] en la suma anterior podemos sacar a[i]
de la suma interior y conservar un resultado intermedio T.

```text
T[r,c] = Σⱼ b[j] E[r,c−j]
S[r,c] = Σᵢ a[i] T[r−i,c]
```

El [algoritmo separable](../image_processing/operations/neighborhood.py)
mantiene T entero y aplica el mismo borde por eje. Divide solo al final por
D = (Σᵢ a[i])(Σⱼ b[j]). Para una imagen de R × C y un núcleo de P × Q,
el recorrido directo visita RCPQ posiciones y el separable RC(P+Q).
Si las cuatro dimensiones valen N, se pasa de N⁴ a 2N³. Con núcleo fijo,
ambos costes crecen proporcionalmente al número de píxeles.

En `test_separable_corner_sums` usa las filas (10,20,30) y (40,50,60).
Para media, a = b = (1,1,1) y D = 9. Para binomial, a = b = (1,2,1) y
D = 16. En la esquina superior izquierda, con réplica, las sumas
horizontales binomiales son 10 + 20 + 20 = 50 y 40 + 80 + 50 = 170.
La suma vertical es 50 + 2 × 50 + 170 = 320.

| Borde | Media, suma → salida | Binomial, suma → salida |
| --- | ---: | ---: |
| Ceros | 120 → 13 | 210 → 13 |
| Réplica | 210 → 23 | 320 → 20 |
| Reflexión sin repetir el extremo | 330 → 37 | 480 → 30 |

La prueba verifica cada suma de esquina y compara los seis píxeles de
ambos métodos en cada configuración. Para repetir la comparación visual,
usa la misma entrada en **Convolución y correlación** y **Vecindades**
con tamaño 3 × 3 y borde idéntico. Mantén la entrada original entre
cálculos. **Vecindades** realiza las dos pasadas internamente.
