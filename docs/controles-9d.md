# Controles de mediana y morfología · 9D

Desde la raíz del proyecto, con Python 3.13 y el entorno del [README](../README.md)
activo, ejecuta los [tres controles sintéticos](../tests/test_filters_9d.py).

```sh
python -B -m unittest tests.test_filters_9d.StepTests -v
python -B -m unittest tests.test_filters_9d.BinaryShapeTests -v
```

Los tres pasaron con los resultados que siguen. Se exige igualdad exacta en
enteros y máscaras, y error absoluto máximo de 10⁻⁹ en medias y contrastes
antes de cuantizar. Las coordenadas son (x, y) desde cero, con acceso [y, x].

## 7.9 · ¿Cuánto contraste sobrevive a dos impulsos?

Construye tres filas idénticas de siete muestras `30 30 30 30 210 210 210`.
El [generador](../image_processing/operations/median.py) recorre las filas con
`Random(79)` y extrae dos uniformes p y q por píxel. Con α = 0,07, solo dos
pares satisfacen p ≤ α. En (2, 1) salen aproximadamente (0,0410, 0,9123),
que dan sal (255). En (5, 1) salen (0,0612, 0,0976), que dan pimienta (0)
por ser q < 0,5. La probabilidad por píxel permite obtener dos impulsos en
21 muestras. La fila central queda en `30 30 255 30 210 0 210`.

Compara ambos filtros sobre las mismas ventanas de 3 × 3 recortadas a la
imagen. Ordena de mayor a menor con Quick Sort, toma el índice entero
`n // 2` y compara ese valor con la suma dividida entre n.

| Centro | Ventana ordenada | Mediana | Media |
| --- | --- | ---: | ---: |
| (3, 1) | 255, 210, 210, 210, 30, 30, 30, 30, 30 | 30 | 1035/9 |
| (4, 1) | 210, 210, 210, 210, 210, 30, 30, 30, 0 | 210 | 1140/9 |
| (4, 0) | 210, 210, 210, 30, 30, 0 | 30 | 690/6 |

La mediana recuperó toda la fila central. El salto entre las columnas 3 y 4
fue 210 − 30 = **180** para la mediana y (1140 − 1035)/9 = **35/3** para
la media. En la fila superior, la ventana de seis muestras dejó solo tres
valores altos. El índice 3 eligió el menor de los dos centrales y desplazó
el borde. La preservación depende de la mayoría local.

## 7.10 · Separar un punto o unirlo al bloque

Usa [morfología binaria](../image_processing/operations/morphology.py) con
un cuadrado centrado de 3 × 3. Cada `#` vale 255 y cada punto vale 0.
La dilatación D exige al menos un blanco y la erosión E exige que todas
las posiciones activas sean blancas. En cada pasada el exterior vale cero.

```text
X         E(X)      D(E(X))   D(X)      E(D(X))
.......   .......   .......   #####..   .......
.###...   .......   .###...   #######   .###...
.###.#.   ..#....   .###...   #######   .#####.
.###...   .......   .###...   #######   .###...
.......   .......   .......   #####..   .......
```

Solo cabe un cuadrado completo en X, centrado en (2, 2). La apertura
D(E(X)) recuperó el bloque de nueve blancos y eliminó el punto aislado.
En D(X) las tres filas centrales quedaron llenas. El cierre E(D(X)) añadió
el puente en (4, 2) y conservó el punto, para un total de once blancos.
Las dos composiciones dieron las mismas máscaras al repetirlas sobre sus
respectivos resultados.

### Borde exterior y signo

Cambia a una cruz de 3 × 3 con centro y cuatro vecinos axiales. Coloca
una escuadra en la esquina superior izquierda.

```text
X      D(X)   |X − D(X)|
##..   ###.   ..#.
#...   ##..   .#..
....   #...   #...
```

El centro activo garantiza que D(X) contiene a X. Al restar como enteros
con signo, X − D(X) dio **−255** en (2, 0), (1, 1) y (0, 2), y cero en el
resto. La vista muestra la magnitud 255 en esos tres puntos. Restar en
`uint8` produciría 1 por desbordamiento. El cierre de esta escuadra quedó
vacío porque ninguna cruz completa cabe en la dilatación recortada. Este
caso comprueba el efecto de volver a extender por ceros en la segunda pasada.
