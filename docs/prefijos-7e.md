# 7E · Sumar un rectángulo con cuatro lecturas

La [implementación](../image_processing/operations/integral.py) sigue los
apartados 4.7 y 4.7.1 de los [apuntes de Calderón](trazabilidad-calderon.md).
Las coordenadas se escriben como `(x, y)`, con origen arriba a la izquierda.
En una matriz se accede primero a la fila y después a la columna, `I[y, x]`.

<a id="derivacion"></a>

## Derivación

Para un plano gris de alto `h` y ancho `w`, la ecuación (4.10) define
`H[y,x]` como la suma de los píxeles desde el origen hasta `(x,y)`, inclusive.
Guardamos ese valor en `P[y+1,x+1]`. La fila 0 y la columna 0 de `P` son
ceros. Así, al pedir la suma anterior a la primera fila se lee un cero
en lugar de acceder por error a la última fila con un índice negativo.

La unión de los prefijos superior e izquierdo cuenta dos veces su
intersección y deja fuera el píxel actual. Al corregir ambos términos se
obtiene la recurrencia de (4.11).

```text
P[y+1,x+1] = P[y,x+1] + P[y+1,x] − P[y,x] + I[y,x]
```

La diferencia `P[y+1,x] − P[y,x]` suma solo la fila actual hasta la
columna anterior. En cada fila, `integral_image` comienza con un acumulador
en cero, le añade `I[y,x]` y lo suma a `P[y,x+1]`. Cada píxel se lee una vez.

Para el rectángulo de `(x0,y0)` a `(x1,y1)`, `rectangle_terms` devuelve
los cuatro valores de (4.12) en este orden.

| Término | Lectura | Región |
| --- | --- | --- |
| A | `P[y1+1,x1+1]` | Todo hasta la esquina inferior derecha |
| B | `P[y0,x1+1]` | Franja superior |
| C | `P[y1+1,x0]` | Franja izquierda |
| D | `P[y0,x0]` | Intersección de ambas franjas |

Al restar B y C se quita dos veces D. Por eso `rectangle_sum` devuelve
**A − B − C + D**. Los cuatro accesos solo requieren tres operaciones
aritméticas. Se presupone una tabla creada por `integral_image`. La
consulta valida tipo, forma y coordenadas sin volver a recorrer la tabla.

### Índices y bordes del algoritmo 3

- La fórmula incluye ambos extremos. Aunque el pie del algoritmo escribe
  diferencias de coordenadas, el tamaño en píxeles es
  `(y1−y0+1) × (x1−x0+1)`. Un rectángulo con extremos iguales contiene un píxel.
- Se recorren las filas de 0 a `h−1` y las columnas de 0 a `w−1`. En la
  inicialización impresa se repite `s1`. El cuarto término `s3` corresponde
  a D y vale cero cuando `x0=0` o `y0=0`.
- `clipped_box` intersecta la ventana centrada en el píxel, de radios
  enteros no negativos `rx, ry`, con la imagen. `box_sums` suma con pesos
  unitarios y sin dividir por el área. Recortar equivale a extender con
  ceros para esta convolución. El núcleo es simétrico en ambos ejes.

### Coste y precisión

Recalcular cada prefijo desde el origen cuesta O(h²w²). Construir la tabla
cuesta O(hw) en tiempo y espacio. Una vez construida, cada rectángulo
cuesta O(1) frente a O(área) en `direct_sum`. Todo el mapa de cajas cuesta
O(hw) y ocupa otra matriz de `h × w`, incluso con radios mayores que la
imagen. Los tres recorridos comprueban la cancelación al inicio de cada fila.

Para gris `uint8`, la suma máxima es `255 × h × w`. Antes de reservar
la tabla se exige que quepa en `int64`. Las lecturas producen enteros
de Python para operar sin redondeo ni desbordamiento intermedio. Tanto
los prefijos como las sumas de caja se guardan en `int64`.

## Ejemplo

En 4.7.1 (pp. 72–73), la imagen tiene cinco filas de siete unos. Cada
prefijo es el área `(y+1)(x+1)`. La primera matriz omite el margen de ceros
de P. La segunda muestra la convolución con una caja de 3 × 3.

```text
H = P[1:,1:]                  Caja de radios (1,1)
 1  2  3  4  5  6  7          4  6  6  6  6  6  4
 2  4  6  8 10 12 14          6  9  9  9  9  9  6
 3  6  9 12 15 18 21          6  9  9  9  9  9  6
 4  8 12 16 20 24 28          6  9  9  9  9  9  6
 5 10 15 20 25 30 35          4  6  6  6  6  6  4
```

En el centro `(3,2)` se toma desde `(2,1)` hasta `(4,3)` y se obtiene
`20 − 5 − 8 + 2 = 9`. En `(0,0)` solo caben dos filas y dos columnas,
por lo que la suma es `4 − 0 − 0 + 0 = 4`.

## Experimento

Desde la raíz del repositorio con el entorno activo, ejecutar las
[pruebas sintéticas](../tests/test_integral.py).

```sh
python -B -m unittest discover -s tests -p test_integral.py -v
```

En la verificación de 7E pasaron las siete pruebas. `test_example_471`
contrastó las dos matrices con los valores impresos. Para detectar
intercambios de ejes que podrían pasar inadvertidos con unos,
`test_all_rectangles` comprobó los 137 rectángulos de cinco vistas de
una matriz no uniforme, incluidas una fila, una columna y un único píxel.
`test_boxes_against_direct` probó los 12 centros de una imagen de 3 × 4
con 30 pares de radios, desde cero hasta 10⁵⁰. Las 360 sumas coincidieron
exactamente con el recorrido directo. Las otras pruebas cubren precisión,
cancelación en la segunda fila y rechazo de entradas inválidas.
