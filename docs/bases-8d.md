# 8D · Del reflejo a las cuatro bases de cosenos

En el [motor](../image_processing/operations/dct.py) los índices empiezan
en cero. Las muestras son reales finitas y el cálculo usa `float` de Python
sin cuantizar. Para comparar los resultados de estos casos usamos tolerancia
absoluta de 10⁻⁹. Los últimos decimales pueden variar con la plataforma.

## Experimento reproducible

Desde la raíz, en el entorno del proyecto, ejecutar el siguiente programa.
La función `error` mide la mayor diferencia absoluta, incluido cualquier
residuo imaginario. La última columna de cada tipo da el error de vuelta.

```sh
python -B - <<'PY'
from image_processing.operations.dct import (
    basis, dct, dct_ii_from_dft, even_extension, odd_cosine,
)
from image_processing.operations.fourier import transform1d

def error(a, b):
    return max(abs(u - v) for u, v in zip(a, b, strict=True))

x = (1, 2, 3, 4)
c = odd_cosine(x)
print(c, error(transform1d(even_extension(x)), even_extension(c)))
print(odd_cosine(c, inverse=True))
print(error(dct(x), dct_ii_from_dft(x)))
for y in ((3,) * 4, (1, -3, 5, 0, 8)):
    print(dct(y), error(y, dct(dct(y), inverse=True)))

for kind in range(1, 5):
    b = basis(4, kind)
    gram = max(abs(sum(u*v for u, v in zip(row, other)) - (i == j))
               for i, row in enumerate(b) for j, other in enumerate(b))
    a = dct(x, kind)
    print(kind, a, gram, sum(u*u for u in a), error(x, dct(a, kind, inverse=True)))
PY
python -B -m unittest discover -s tests -p 'test_dct.py' -v
```

Las [pruebas](../tests/test_dct.py) amplían el experimento con impulsos,
vectores de longitud uno, filas de imagen y entradas inválidas.

<a id="s61"></a>
## 6.1 · Simetría alrededor de cero

Sea M = 2N−1. `even_extension` conserva x[0] una sola vez y coloca cada
x[n] con 1 ≤ n < N en las posiciones n y M−n. La [DFT](fourier.md) de
signo negativo asocia a ese par las exponenciales de ángulos opuestos
±2πnk/M, cuya suma es dos veces el coseno. Por tanto (6.28) se reduce a

```text
C[k] = x[0] + 2 Σ(n=1…N−1) x[n] cos(2πnk/M).
```

La salida también es real y par porque cos(2πn−θ) = cos(θ).
`odd_cosine` calcula solo los N valores independientes. El adjetivo
*impar* se refiere a la longitud del periodo. En el ejemplo de cuatro
muestras, al reflejar C y comparar las siete posiciones contra la DFT
compleja se obtiene un error máximo de 2.89 × 10⁻¹⁵
(`test_odd_extension`).

<a id="s611"></a>
## 6.1.1 · Extremos de la inversa

En la DFT inversa se intercambian los índices y se invierte el signo de
ambos ángulos. La suma del par permanece igual y se divide entre M por
la normalización de Fourier. Así (6.29) equivale a aplicar la misma suma
a C y dividir entre 2N−1. Para N = 1 queda x[0] sin cambio.
`odd_cosine(c, inverse=True)` recuperó los extremos 1 y 4 con error
máximo en el vector de 4.44 × 10⁻¹⁶. En `test_odd_inverse_endpoints`
dos impulsos aislados comprueban que solo el origen queda sin duplicar.

<a id="s612"></a>
## 6.1.2 · Cuatro muestras, siete posiciones

Para x = (1, 2, 3, 4) el periodo es (1, 2, 3, 4, 4, 3, 2). Su suma vale
19 y fija el coeficiente de frecuencia cero. Estos son los resultados
redondeados de `test_example_612`.

| Cálculo | Valores |
| --- | --- |
| DFT del periodo | 19, −5.048917, −0.307979, −0.643104, −0.643104, −0.307979, −5.048917 |
| Suma (6.28) | 19, −5.048917, −0.307979, −0.643104 |
| Inversa (6.29) antes de redondear los coeficientes | 1, 2, 3, 4 |

<a id="s62"></a>
## 6.2 · Simetría alrededor de media muestra

Ahora se concatena x con su reverso completo. La longitud es 2N y los
pares están en n y 2N−1−n. Sea F la DFT de este periodo. Con θ = πk/N,
cada par aporta x[n] veces

```text
exp(−iθn) + exp(iθ(n+1)) = 2 exp(iθ/2) cos(θ(n+1/2)).
```

La fase común se elimina **antes** de tomar la parte real. La suma de
(6.31) y sus conversiones a los coeficientes ortonormales A de tipo II son

```text
R[k] = exp(−iπk/(2N)) F[k] = 2 Σ(n=0…N−1) x[n] cos(π(n+1/2)k/N)
A[0] = R[0]/(2√N)                  R[0] = 2√N A[0]
A[k] = R[k]/√(2N)   para 0 < k < N     R[k] = √(2N) A[k]
```

La diferencia de pesos procede de la norma de la fila constante, √N,
frente a √(N/2) en las demás filas de cosenos. En el ejemplo R[0] = 20
y A[0] = 5. La ruta `dct_ii_from_dft` y la proyección directa `dct`
difieren como máximo en 1.05 × 10⁻¹⁵. `test_phase_and_scale_631`
contrasta también la fase compleja, la suma sin normalizar y F[N] = 0.

<a id="s621"></a>
## 6.2.1 · Invertir la DCT-II

La frecuencia N se anula porque cos(π(n+1/2)) = 0. Al reconstruir el
periodo con la DFT inversa, la continua queda sola y las frecuencias
k y 2N−k son conjugadas. Al reponer la fase de F, cada par aporta
2R[k] cos(π(n+1/2)k/N). Tras dividir entre 2N resulta

```text
x[n] = (R[0]/2 + Σ(k=1…N−1) R[k] cos(π(n+1/2)k/N)) / N.
```

En (6.33) la media muestra recae en k y la continua lleva el mismo peso
que el resto. Aplicar esa expresión literalmente a R = (24, 0, 0, 0),
obtenida de (3, 3, 3, 3), daría 6 en n = 0. La expresión anterior da
3 en todas las posiciones. Al sustituir las conversiones de A se obtiene
la traspuesta de la base II, que implementa `dct(a, 2, inverse=True)`.
`test_inverse_ii` verifica ambas vías. Con la base ortonormal el error
máximo fue 8.88 × 10⁻¹⁶ para la constante y 3.55 × 10⁻¹⁵ para
(1, −3, 5, 0, 8).

<a id="s622"></a>
## 6.2.2 · Tipos, pesos e inversas

Cada fila de `basis(N, tipo)` proyecta la entrada mediante
A[k] = Σ B[k,n] x[n]. Sea h(j) = 1/√2 en j = 0 y 1 en los demás índices.
Para el tipo I, L = N−1 y p(j) vale 1/√2 en **ambos** extremos 0 y L,
y 1 en el interior. Solo el tipo I exige N ≥ 2. Los otros admiten N ≥ 1.

| Tipo | B[k,n] | Inversa |
| --- | --- | --- |
| I | √(2/L) p(k) p(n) cos(πkn/L) | I |
| II | √(2/N) h(k) cos(πk(n+1/2)/N) | III |
| III | √(2/N) h(n) cos(π(k+1/2)n/N) | II |
| IV | √(2/N) cos(π(k+1/2)(n+1/2)/N) | IV |

**Cómo comprobar los factores.** Para II y IV, el producto de dos
cosenos es la semisuma de los cosenos de su diferencia y de su suma.
La suma sobre n de cos(πm(n+1/2)/N) es cero para 1 ≤ m < 2N, pues
la progresión geométrica da sen(πm)/(2 sen(πm/(2N))). En m = 0 vale
N. Solo sobreviven las diferencias entre frecuencias iguales y, en
la continua de II, también la suma. De ahí las normas de 6.2.
III toma la traspuesta de II. Para I, la suma de cos(πmn/L) ponderada
con p(n)² es la mitad de la suma sobre un periodo de 2L muestras,
por reflexión. Vale L si m es múltiplo de 2L y cero en otro caso.
Sobre la diagonal sobreviven dos términos en k = 0 y k = L, lo que
explica el segundo peso p(k). Así BBᵀ = I para los cuatro tipos.

**Correspondencia con la tabla de la página 136.** Los pesos anteriores
expresan los cuatro tipos en una misma convención ortonormal. En I,
repartir los pesos de los extremos entre entrada y salida hace simétrica
la matriz. En II y III la tabla emplea factores distintos que se compensan
al invertir, pero no conservan por separado la energía en general.
En IV la tabla repite el ángulo de II. Con ese ángulo y el factor √(2/N)
la primera fila tendría norma √2. Desplazar ambos índices media muestra
da la base simétrica y autoinversa comprobada en `test_known_weights`.

Para (1, 2, 3, 4) la energía Σ A[k]² se mantuvo en 30 a la precisión
mostrada. El error de ortogonalidad es el máximo absoluto de BBᵀ−I.

| Tipo | Coeficientes redondeados | Ortogonalidad | Error de vuelta |
| --- | --- | ---: | ---: |
| I | 4.927993, −2.140299, 0.845510, −0.647395 | 3.05 × 10⁻¹⁶ | 1.78 × 10⁻¹⁵ |
| II | 5, −2.230442, 0, −0.158513 | 2.22 × 10⁻¹⁶ | 8.88 × 10⁻¹⁶ |
| III | 4.388955, −3.071930, 1.071930, −0.388955 | 2.22 × 10⁻¹⁶ | 8.88 × 10⁻¹⁶ |
| IV | 3.599737, −3.339911, 1.771408, −1.658012 | 4.44 × 10⁻¹⁶ | 1.11 × 10⁻¹⁵ |

`test_four_bases` repite el control con N = 1, 2, 5 y 8 donde procede.
La ruta directa utiliza tiempo y espacio cuadráticos en N. Las matrices
son tuplas inmutables y se reutilizan hasta ocho bases recientes.
