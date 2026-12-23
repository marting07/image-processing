# 7C · Exponenciales y convolución

La primera práctica compara dos maneras de sumar potencias. La segunda
comprueba cuántos términos intervienen en cada muestra. La tercera mide
qué cambia al filtrar un tono complejo que se repite indefinidamente.

Desde la raíz del proyecto, con el entorno activo, ejecutar las
[pruebas](../tests/test_exponential_response.py) del
[motor](../image_processing/operations/exponential_response.py).

```sh
python -B -m unittest tests.test_exponential_response -v
```

Los índices empiezan en cero. Se usan escalares de doble precisión sin
cuantización ni normalización automática. En estos ejemplos pequeños se
comparan valores binarios exactos cuando procede y se admite un error
absoluto de hasta 10⁻¹² en las demás comparaciones. El residuo es el máximo
de los módulos de las diferencias entre salida medida y predicha.

<a id="s432"></a>
## 4.3.2 · Suma geométrica

Sea S_N(a) = 1 + a + … + aᴺ. Al restar a S_N de S_N se cancelan las
potencias desde 1 hasta N y queda (1 − a) S_N = 1 − aᴺ⁺¹. Así,

```text
S_N(a) = (1 − a^(N+1)) / (1 − a)    si a ≠ 1
S_N(1) = N + 1                       por conteo de términos
```

`geometric_sums(a, N)` devuelve la suma directa y la expresión cerrada.
Para 0.5 < a < 1.5 y a ≠ 1 se evalúa el cociente equivalente
`expm1((N+1) * log1p(a-1)) / (a-1)` para reducir la cancelación cerca de uno.

En `test_geometric_sums`, S₃(0.5) = 1 + 0.5 + 0.25 + 0.125 = 1.875
y S₄(1) = 5 por ambos métodos. Con |a| < 1 la potencia final tiende a
cero y el límite es 1/(1 − a). S₅₀(0.5) queda a menos de 10⁻¹² de 2.
Para |a| ≥ 1 los términos no tienden a cero. En particular, con a = −1
las sumas alternan entre 1 y 0, y con a = 1 crecen sin límite.

<a id="s433"></a>
## 4.3.3 · Tres ejemplos con soporte explícito

### 1. Potencias causales y ventana fija

Tomar x[n] = αⁿ y h[n] = βⁿ para n ≥ 0, ambas nulas antes del origen.
El término de índice cero vale 1 incluso para base cero. Para n ≥ 0
se solapan k = 0,…,n. Al factorizar βⁿ se obtiene

```text
y[n] = Σ α^k β^(n−k) = β^n S_n(α/β)            si β ≠ 0
     = (β^(n+1) − α^(n+1)) / (β − α)           si α ≠ β
     = (n+1) α^n                               si α = β
```

La segunda igualdad para bases distintas también se obtiene multiplicando
la suma por β − α y cancelando términos. Vale incluso si β = 0.
`causal_response` factoriza la base de mayor magnitud para evitar razones
grandes. Con ambas bases cero se obtiene un impulso. El motor calcula la
[convolución completa](../image_processing/operations/sequence_filter.py)
de dos ventanas de longitud L y toma las primeras L salidas. En ese tramo
la suma causal es exacta. Las muestras posteriores dependen del truncamiento.

En `test_causal_bases` con L = 4 ambos métodos dan residuo cero.

| α | β | y[0] | y[1] | y[2] | y[3] |
| --- | --- | --- | --- | --- | --- |
| 0.5 | 0.25 | 1 | 0.75 | 0.4375 | 0.234375 |
| 0.5 | 0.5 | 1 | 1 | 0.75 | 0.5 |

El ejemplo de los apuntes mantiene M términos, k = 0,…,M−1. Para
repetirlo en `test_fixed_window`, elegir M = 3, α = 0.5 y β = 0.25.
Usar tres muestras de x y cinco de h. En n = 2,…,4 caben los tres
productos de convolución y dan βⁿ S₂(α/β). En n = 0,…,2 caben los tres
productos de correlación Σ x[k] h[n+k] = βⁿ S₂(αβ). Se llama a
`correlate(h, x, mode="same")` porque el segundo argumento es la plantilla
conjugada, aquí real. En n = 2 se obtienen 0.4375 y 0.0712890625,
respectivamente. Fuera de esos intervalos hay que contar el solapamiento.

### 2. Respuesta al impulso

En Σ δ[k] h[n−k] solo queda k = 0. Para h = (1, 3, −2),
`convolve((1,), h)` devuelve (1, 3, −2).

### 3. Diferencia hacia atrás

Restar las sumas en n y n−1 da Σ x[k] (h[n−k] − h[n−1−k]).
Por tanto, Δ(x ∗ h) = x ∗ Δh. Para x = (2, −1) y el h anterior,
x ∗ h = (2, 5, −7, 2). Convolucionar con (1, −1) da (2, 3, −12, 9, −2).
El último valor recoge el regreso a cero. `test_impulse_and_difference`
comprueba los ejemplos 2 y 3 con soporte completo y ceros exteriores.

<a id="s48"></a>
## 4.8 · Ganancia y fase de un sistema lineal e invariante en el tiempo

Para x[n] = zⁿ en **todos** los enteros, z ≠ 0, si la suma converge
absolutamente se puede extraer el factor independiente de k.

```text
y[n] = Σ h[k] z^(n−k) = z^n H(z)
H(z) = Σ h[k] z^(−k)
```

Con un filtro finito causal solo se recorren sus coeficientes desde k = 0.
Para z = exp(j 2πm/N), m entero, zᴺ = 1. Así x[(n−k) mod N] coincide
con x[n−k] incluso a la izquierda del origen. La extensión periódica
reproduce exactamente la entrada bilateral en este caso. Una ventana
rellena con ceros introduce un transitorio. Tampoco se puede repetir
arbitrariamente una ventana si zᴺ ≠ 1.

En `periodic_response` la predicción multiplica cada muestra por H
calculada con ángulo negativo. La medición usa la convolución periódica.
Como x[0] = 1, el módulo y el argumento de y[0] dan ganancia y fase en
radianes. Si el módulo no supera 10⁻¹² Σ |h[k]| se indica fase indefinida
(`None`). Se conserva la ganancia observada, incluido el redondeo.

Con h = (0.5, 0.5), N = 8 y m = 2 la entrada repite (1, j, −1, −j).
La salida empieza en (1 − j)/2 y cada paso multiplica por j, de modo
que conserva la frecuencia. Con ceros exteriores empieza en 0.5.
Cambiar a m = 4 cancela las muestras alternantes. El tono desaparece.

| m | H teórica | Ganancia medida | Fase medida | Residuo |
| --- | --- | --- | --- | --- |
| 2 | (1 − j)/2 | 0.707107 | −π/4 | 2.22 × 10⁻¹⁶ |
| 4 | 0 | 4.29 × 10⁻¹⁶ | Indefinida | 4.90 × 10⁻¹⁶ |

`test_gain_and_phase` y `test_null_response` verifican ambas filas.
Por linealidad, una suma finita Σ aᵣ zᵣⁿ produce Σ aᵣ H(zᵣ) zᵣⁿ.
`test_superposition` suma los armónicos 1 y −2 de N = 8 con pesos
2 y −j. Para h = (1, −2, 0.5) las ocho diferencias tienen módulo
inferior a 10⁻¹².
