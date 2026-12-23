# DCT-II en dos dimensiones

<a id="s624"></a>

## 6.2.4 · Separabilidad en una matriz rectangular

Para un plano real de alto H y ancho W, la muestra P[y,x] tiene fila y y
columna x. En las ecuaciones (6.34)–(6.36) de los apuntes usamos índices
distintos para las frecuencias vertical v y horizontal u. El reflejo par
respecto de los bordes de cada eje empareja las posiciones ±(j+½).
Al sumar sus exponenciales se obtiene 2 cos(π k (j+½)/N). Tras normalizar
cada eje, la [base 1D](../image_processing/operations/dct.py) es

```text
B_N[k,j] = α_N(k) cos(π k (j+½)/N)
α_N(0) = 1/√N       α_N(k>0) = √(2/N)
```

El producto de los dos factores depende por separado de y y de x.
Podemos reagrupar la suma finita y reutilizar los resultados por columna.

```text
C[v,u] = Σ_y Σ_x B_H[v,y] P[y,x] B_W[u,x]
M[v,x] = Σ_y B_H[v,y] P[y,x]
C[v,u] = Σ_x M[v,x] B_W[u,x]
```

Al empezar por filas se obtiene primero R = P B_Wᵀ y después B_H R.
Ambos órdenes dan C = B_H P B_Wᵀ. Como las bases son ortonormales,
B_Hᵀ C B_W recupera P y la suma de cuadrados se conserva.
El [motor](../image_processing/operations/dct_planes.py) usa planos
`uint8` o `float64` de 1 a 512 muestras por eje. Las dos pasadas conservan
signo y doble precisión, sin relleno ni redondeo a entero.

### Tres formas de calcular los coeficientes

- `direct2d` evalúa los cosenos en la suma doble sin consultar las bases.
  Requiere (HW)² términos y se limita a 16 muestras por eje.
- `passes` devuelve el plano intermedio y el final. Requiere HW(H+W)
  términos y permite cambiar el orden de las pasadas.
- `dct2d` empieza por columnas y admite inversión y cancelación por línea.
  Usa sumas de base en bloques de 8 × 8. En cada eje de longitud N potencia
  de dos desde 16 reutiliza la [FFT radix 2](../image_processing/operations/fourier.py)
  del laboratorio y prepara raíces y giros una vez por pasada.

Para la ruta rápida se colocan primero las muestras de índice par en orden
creciente y luego las impares en orden decreciente. Sea V la FFT de esa
permutación. Una muestra de índice 2j queda en j y la de índice 2j+1 en
N−1−j. Al multiplicar V[k] por exp(−iθ), con θ = πk/(2N), sus fases son
−(4j+1)θ y (4j+3)θ, respectivamente. La parte real produce exactamente
los cosenos de la suma sin normalizar A[k]. La simetría conjugada de V
da A[N−k] = −Im(V[k] exp(−iθ)) para k > 0. Así, al quitar la escala α
en la inversa, se reconstruye V[0] = A[0] y
V[k] = (A[k] − i A[N−k]) exp(iθ) para k > 0. Finalmente se aplica la FFT
con signo positivo, se divide por N y se deshace la permutación.

### Control reproducible

Con los números de 1 a 15 por filas, la primera columna suma 18 y la
primera fila suma 15. Por eso M[0,0] = 18/√3 y R[0,0] = 15/√5. En ambos
casos C[0,0] = 120/√15 ≈ 30,983867. La variación vertical da
C[1,0] = −5√10, lo que permite detectar una transposición.

Desde la raíz, con el entorno del proyecto, ejecutar
`python -B -m unittest discover -s tests -p test_dct_planes.py -v`
y repetir esta medición antes de cuantizar.

```python
import numpy as np
from image_processing.operations.dct_planes import dct2d, direct2d, passes

def error(a, b):
    return max(abs(float(x) - float(y)) for x, y in zip(a.flat, b.flat))

p = np.array([[1 + 5*y + x for x in range(5)] for y in range(3)], dtype=np.uint8)
m, c = passes(p)
r, other = passes(p, columns_first=False)
print(m[0, 0], r[0, 0], c[0, 0], c[1, 0])
print(error(c, direct2d(p)), error(c, other), error(p, dct2d(c, inverse=True)))
q = np.array([[(17*x + 13*y + x*y) % 256 for x in range(512)]
              for y in range(512)], dtype=np.uint8)
print(error(q, dct2d(dct2d(q), inverse=True)))
```

| Comparación | Máximo absoluto observado |
| --- | ---: |
| Columnas y filas frente a suma doble, 3 × 5 | 3,55 × 10⁻¹⁵ |
| Cambio de orden, 3 × 5 | 7,11 × 10⁻¹⁵ |
| Reconstrucción, 3 × 5 | 4,44 × 10⁻¹⁵ |
| Reconstrucción rápida, 512 × 512 | 2,27 × 10⁻¹³ |

La tolerancia absoluta es 10⁻⁹. Las [pruebas](../tests/test_dct_planes.py)
también contrastan la FFT con la suma doble en 16 × 16, combinan ejes
rápidos y ordinarios, verifican energía, tamaños unitarios y entradas
inválidas y cancelan en la segunda pasada.
