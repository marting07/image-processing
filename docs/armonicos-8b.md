# 8B · De un periodo a las mariposas de la FFT

En los apartados 5.1–5.3.3 de Calderón, la señal es un periodo de N muestras.
El tiempo n avanza de izquierda a derecha en una fila. Las frecuencias k
se leen en orden natural de 0 a N−1, con la continua al principio. Tanto n
como k se extienden módulo N. Usaremos i para la unidad imaginaria (`1j`
en Python), doble precisión y tolerancia absoluta de 10⁻⁹ sobre el error
complejo, sin cuantizar. Los recuentos enteros se comparan exactamente.

Desde la raíz, con el entorno activo, ejecute las [pruebas](../tests/test_harmonics.py)
con `python -B -m unittest discover -s tests -p test_harmonics.py -v`.
Para repetir las prácticas siguientes, abra `python -B` y ejecute primero
estas importaciones del [motor](../image_processing/operations/fourier.py)
y de los [ejemplos](../image_processing/operations/harmonics.py).

```python
from cmath import exp
from math import tau
from image_processing.operations.fourier import transform1d, fft_stages
from image_processing.operations.harmonics import FOUR, PULSE, EIGHT, harmonic_sum, operation_counts
```

<a id="s51"></a>
## 5.1 · Representación de señales periódicas

La columna φₖ[n] = exp(2πikn/N) completa k vueltas en N muestras.
Su periodo mínimo es N/mcd(N,k), pues k veces el periodo debe ser
múltiplo de N. Para k = 0 queda la constante 1.

El producto interno de las columnas r y k suma las potencias de
q = exp(2πi(k−r)/N) desde el exponente 0 hasta N−1. Si r = k se
suman N unos. En otro caso, multiplicar la suma por 1−q cancela los
términos interiores y deja 1−qᴺ = 0. Las N columnas ortogonales forman
una base. Cada proyección X[k] se divide por la norma al cuadrado N
al sintetizar el periodo **x[n] = Σₖ X[k]φₖ[n]/N**.

```python
tone = tuple(exp(2j * tau * n / 5) for n in range(5))
print(transform1d(tone))
for m in (2, 3):
    print(harmonic_sum(tone, m))
```

La proyección produce (0, 0, 5, 0, 0). Las dos primeras frecuencias
aportan cero y la tercera recupera el tono. Repita para k = 0…4
sustituyendo `2j` por `k*1j` y usando m igual a k y k+1.

<a id="s52"></a>
## 5.2 · Cálculo de la transformada discreta de Fourier

Multiplique la síntesis por el conjugado de φᵣ[n] y sume en n.
La ortogonalidad elimina todas las columnas salvo r y su factor N
cancela el divisor. Queda **X[r] = Σₙ x[n] exp(−2πirn/N)**.
La pasada vertical de una fila solo multiplica por 1.

```python
row = (2+3j, -1, 4j)
print(transform1d(row))
print(tuple(sum(x * exp(-1j*tau*r*n/3) for n, x in enumerate(row)) for r in range(3)))
```

Ambas rutas dan X[0] = 2+3i−1+4i = 1+7i. La prueba `test_direct_row`
compara las tres componentes con el plano 1 × 3.

<a id="s521"></a>
## 5.2.1 · Signo y escala

Como exp(−2πi) = 1, basta una tabla de N raíces indexada por (kn) módulo N.
El impulso en n = 1 selecciona directamente las raíces. Al invertir se
conjugan y se aplica el factor 1/N de la síntesis.

```python
unit = (0, 1, 0, 0)
print(transform1d(unit))
print(transform1d(unit, inverse=True))
```

Se obtiene (1, −i, −1, i) en la directa y (1, i, −1, −i)/4 en la inversa
del mismo impulso. Así se comprueban los signos de forma independiente.

<a id="s522"></a>
## 5.2.2 · Cuatro muestras

Para (1, 4, 1, 1), la constante 1 aporta 4 en continua y cero en el
resto. Sobran tres unidades en n = 1. Sumando tres veces la directa
anterior se obtiene **(7, −3i, −3, 3i)**. Al invertir, la muestra n = 1
vale (7 + 3 + 3 + 3)/4 = 4.

```python
print(transform1d(FOUR))
print(transform1d((7, -3j, -3, 3j), inverse=True))
```

<a id="s523"></a>
## 5.2.3 · Pulso de nueve muestras

El pulso (1, 1, 1, 0, 0, 0, 0, 1, 1) vale uno en 0, ±1 y ±2 módulo 9.
Cada pareja suma dos exponenciales conjugadas. Con θ = 2πk/9 resulta
**X[k] = 1 + 2 cos θ + 2 cos 2θ**. Los primeros cinco coeficientes,
redondeados a seis decimales, son 5, 2.879385, −0.532089, −1 y 0.652704.
Los cuatro restantes repiten X[4] hasta X[1] en orden inverso.

```python
print(transform1d(PULSE))
for m in range(1, 10):
    y = harmonic_sum(PULSE, m)
    print(m, y[1], max(abs(a-b) for a, b in zip(y, PULSE)))
```

Cada paso suma X[m−1]φₘ₋₁[n]/9 al anterior. La primera reconstrucción
vale 5/9 en todas partes. Con dos términos, y[1] ≈ 0.800637 + 0.205648i
porque aún falta k = 8, conjugado del término k = 1. Se conserva la parte
imaginaria durante toda la práctica. Con nueve términos, el error máximo
es inferior a 10⁻⁹. Las pruebas comparan los nueve pasos con la fórmula
de cosenos antes del redondeo.

<a id="s53"></a>
## 5.3 · Transformada rápida de Fourier

Sea Wₙ = exp(−2πi/N), donde el subíndice identifica el tamaño del bloque.
Separando n = 2t y n = 2t+1, los factores comunes usan Wₙ² = exp(−2πi/(N/2)).
Quedan dos DFT de longitud N/2, E para pares y O para impares. En la
segunda mitad de las frecuencias se repiten E y O, pero Wₙ elevado a
N/2 vale −1. Para 0 ≤ k < N/2, una mariposa calcula

```text
u = exp(−2πik/N) O[k]
X[k] = E[k] + u
X[k+N/2] = E[k] − u
```

Repita la separación hasta llegar a una muestra. Esta variante radix 2
requiere N potencia de dos. Compare por ejemplo seis longitudes complejas.

```python
for size in (2, 4, 8, 16, 32, 64):
    x = tuple(complex(t % 5, t % 3 - 1) for t in range(size))
    print(size, max(abs(a-b) for a, b in zip(transform1d(x), transform1d(x, "fft"))))
```

Los seis errores máximos quedan por debajo de 10⁻⁹.

<a id="s531"></a>
## 5.3.1 · Doce mariposas para ocho muestras

Para (3, 2, 1, 5, 9, 4, 7, 6), invertir los tres bits de los índices
da el orden 0, 4, 2, 6, 1, 5, 3, 7. La tabla describe cada pareja por
sus posiciones en la fila anterior. En cada bloque de longitud L se
usan los factores exp(−2πij/L) para j desde 0 hasta L/2−1.

| L | Parejas | Salida |
| --- | --- | --- |
| 1 | Permutación | 3, 9, 1, 7, 2, 4, 5, 6 |
| 2 | 0–1, 2–3, 4–5, 6–7 | 12, −6, 8, −6, 6, −2, 11, −1 |
| 4 | 0–2, 1–3, 4–6, 5–7 | 20, −6+6i, 4, −6−6i, 17, −2+i, −5, −2−i |
| 8 | 0–4, 1–5, 2–6, 3–7 | 37, A, 4+5i, B, 3, conj(B), 4−5i, conj(A) |

Sea a = 1/√2. La pareja 1–5 gira −2+i por a(1−i) y produce
A = −6−a + (6+3a)i al sumar. La pareja 3–7 gira −2−i por −a(1+i)
y da B = −6+a + (−6+3a)i. Las restas producen sus conjugados cruzados.

```python
for stage in fft_stages(EIGHT):
    print(stage)
print(transform1d(EIGHT))
```

La última fila coincide con la suma directa. A ≈ −6.707107 + 8.121320i
y B ≈ −5.292893 − 3.878680i.

<a id="s532"></a>
## 5.3.2 · Coste al duplicar N

La suma directa calcula N productos por cada una de N frecuencias.
Para la FFT, B(1) = 0 y B(N) = 2B(N/2) + N/2. Cada nivel combina
N/2 parejas y hay log₂ N niveles. Así, B(N) = (N/2) log₂ N mariposas.
Cada una usa un producto complejo, incluso para el factor 1, una suma
y una resta. Se cuenta el núcleo 1D, excluyendo preparación de raíces,
copias, permutación y la pasada vertical trivial.

```python
for n in (8, 16, 32, 64):
    print(n, operation_counts(n))
```

| N | Productos directos | Mariposas | Sumas y restas FFT |
| ---: | ---: | ---: | ---: |
| 8 | 64 | 12 | 24 |
| 16 | 256 | 32 | 64 |
| 32 | 1024 | 80 | 160 |
| 64 | 4096 | 192 | 384 |

Al duplicar N, los productos directos se cuadruplican y las mariposas
pasan a 2B(N)+N. Para 32 se recuperan las 160 combinaciones de los
apuntes al contar ambas salidas. El coste crece como N² y N log₂ N,
respectivamente. La tabla mide operaciones, sin estimar tiempos.

<a id="s533"></a>
## 5.3.3 · Caso base y combinación iterativa

Con una muestra, el único factor es exp(0) = 1. La permutación inicial
deja contiguas las hojas de la separación par e impar. El motor duplica
el tamaño de bloque tras cada nivel, por lo que al llegar al último
nivel las dos mitades contienen E y O. Compruébelo en la traza.

```python
print(fft_stages((2j,)))
penultimate = fft_stages(EIGHT)[-2]
for offset in (0, 1):
    print(penultimate[4*offset:4*offset+4], transform1d(EIGHT[offset::2]))
try:
    transform1d(PULSE, "fft")
except ValueError as error:
    print(error)
```

La traza de una muestra contiene solo (2i,) y las dos mitades de cuatro
coinciden con sus DFT. El pulso de nueve muestras falla en radix 2.
Para conservar la rejilla de nueve frecuencias, use la DFT directa.
