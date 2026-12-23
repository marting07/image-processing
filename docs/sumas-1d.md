# Etapa 7C · Sumas en una dimensión

Desde la raíz, con el entorno del laboratorio activo, ejecuta las
[pruebas](../tests/test_sequence_filter.py) del
[motor de sumas](../image_processing/operations/sequence_filter.py).

```sh
python -B -m unittest tests.test_sequence_filter -v
```

Para aislar una comprobación añade, por ejemplo, `-k test_ramp_repetitions`.
Los nombres de cada apartado sirven como filtros. Esta práctica imprime los
rezagos y el desglose de cada producto en el origen.

```sh
python -B - <<'PY'
from image_processing.operations.sequence_filter import (
    convolve, correlate, indices, maxima, reconstruct, terms,
)
x, h = (1, 2, 3), (2, -1)
for method, operation in (("correlation", correlate), ("convolution", convolve)):
    for mode in ("full", "same", "periodic"):
        axis = indices(len(x), len(h), method, mode)
        print(method, mode, dict(zip(axis, operation(x, h, mode), strict=True)))
        print(terms(x, h, 0, method, mode))
ramp = (0, 1, 2, 3, 4)
print(maxima(correlate(ramp * 5, ramp), start=-4))
print(reconstruct((-2, 0, 3.25)))
PY
```

Ambas secuencias empiezan en cero y tienen longitudes positivas N y M.
Se usan reales de doble precisión o complejos con dos componentes de doble
precisión. La suma recorre k de 0 a M−1 sin normalización ni saturación.
Los casos de control tienen resultados exactamente representables y se
comparan por igualdad. `test_invalid_inputs` comprueba, entre otros casos,
que se rechazan señales vacías, resultados no finitos y consultas fuera del eje.

<a id="s41"></a>
## 4.1 · Correlación

En la ecuación 4.8, llama **h** a la plantilla y **x** a la señal donde se
busca. En el código se pasa primero la señal. El producto escalar de la
plantilla con la ventana que empieza en n da
`r[n] = Σ conj(h[k]) x[n+k]`. La conjugación extiende a complejos la
fórmula real y hace que la autocorrelación en cero sume energías.
Con ceros fuera de x, hay solapamiento si n+M−1 ≥ 0 y n ≤ N−1.
Por eso el primer índice de `full` es 1−M.

En `test_complex_correlation`, toma x = (1+2j, 3−j) y h = (2j, 1).
En n = −1, solo el segundo coeficiente alcanza x[0]. En cero se obtiene
(−2j)(1+2j) + (3−j) = 7−3j. Los tres resultados son (1+2j, 7−3j, −2−6j).
En `terms`, cada fila indica k, índice solicitado, fuente efectiva
(`None` para relleno), muestra, peso efectivo y producto.

<a id="s411"></a>
## 4.1.1 · Intercambio, desplazamientos y linealidad

Escribe R(x,h)[n] para la suma anterior. Al sustituir u = n+k queda
`Σ conj(h[u−n]) x[u] = conj(R(h,x)[−n])`. En autocorrelación real se
obtiene simetría par. Con la x compleja anterior, `test_correlation_symmetry`
obtiene (1+7j, 15, 1−7j) y comprueba también el intercambio con M ≠ N.

Sea Dₐx[k] = x[k−a]. Al poner u = k−b en R(Dₐx,Dᵦh)[n], el índice de x
queda u+n−a+b. El máximo se desplaza a la derecha en a−b muestras.
En `test_correlation_shifts`, x = (0,1,2,0) y h = (1,2) dan (0,2,5,2,0)
desde n = −1. Anteponer dos ceros a x, a h o a ambas lleva el pico de
n = 1 a 3, −1 o 1 respectivamente. Se compara el valor en cada rezago,
incluido el margen añadido.

Distribuir la suma sobre αx + βy conserva α y β. Si la combinación ocupa
el lugar de h, los coeficientes se conjugan. `test_correlation_linearity`
verifica ambos casos con α = 2j y β = −1.

<a id="s412"></a>
## 4.1.2 · Rampa repetida

Repite cinco veces la plantilla (0,1,2,3,4) del ejemplo de la página 51.
Cada coincidencia suma 0² + 1² + 2² + 3² + 4² = 30. Al pasar a `maxima`
el origen −4 del eje completo se recuperan **0, 5, 10, 15 y 20**. En
extensión periódica se repite el bloque (30,20,15,15,20).

`test_ramp_repetitions` añade después una copia de amplitud doble.
El máximo único pasa a n = 25 con valor 60. El producto escalar depende
de la amplitud, de modo que el máximo por sí solo no garantiza identidad.
Se conservan todos los empates exactos entre valores reales. Para datos
complejos habría que elegir primero una medida real.

<a id="s42"></a>
## 4.2 · Reconstrucción por impulsos

En `Σ x[k] δ[n−k]`, la delta de Kronecker anula todos los términos salvo
k = n. Para (-2,0,3.25), las aportaciones son (-2,0,0), (0,0,0) y
(0,0,3.25). Si se rotula el eje como −1, 0, 1, los tres impulsos quedan
en las posiciones de la página 53 porque trasladar n y k por igual conserva
n−k. `test_impulse_reconstruction` compara la suma explícita de
`reconstruct` y la convolución con (1,) contra cada muestra original.
El error es cero también en la secuencia compleja (2j,1,−4j,0,7).

<a id="s43"></a>
## 4.3 · Convolución y bordes

Sustituye δ por h en la reconstrucción. Al cambiar el índice de suma
de k a n−k en `Σ x[k] h[n−k]` resulta `Σ h[k] x[n−k]`. El menor índice
de salida con posible solapamiento es 0 y el mayor es (N−1)+(M−1).
Con x = (1,2,3) y h = (2,−1), `test_support_and_products` compara las
sumas con los productos inspeccionados.

| Modo | Eje y extensión de x | Convolución | Correlación |
| --- | --- | --- | --- |
| `full` | Todo solapamiento, ceros fuera | (2,3,4,−3) desde 0 | (−1,0,1,6) desde −1 |
| `same` | 0 a N−1, ceros fuera | (2,3,4) | (0,1,6) |
| `periodic` | 0 a N−1, índice módulo N | (−1,3,4) | (0,1,5) |

El recorte se fija al origen de x. En n = 0, la convolución periódica
lee x[−1] en la posición 2 y suma 2×1 − 3 = −1. Si M > N se siguen
recorriendo los M pesos, aunque se repitan posiciones de x.

<a id="s431"></a>
## 4.3.1 · Propiedades de la convolución completa

Para secuencias finitas extendidas con ceros se puede reordenar la suma.
En `test_convolution_properties` se usan x = (200,−2,3), h = (2,1) y
g = (1,−1).

- **Conmutatividad.** El cambio k → n−k de 4.3 intercambia los factores.
  Ambos órdenes producen (400,196,4,3). Con `same` cada orden retiene la
  longitud de su primer argumento, tres o dos muestras en este caso.
- **Asociatividad.** Al expandir (x∗h)∗g y escribir l = j−k queda
  `Σₖ Σₗ x[k] h[l] g[n−k−l]`. Agrupar la suma interior da x∗(h∗g).
  Ambas rutas producen (400,−204,−192,−1,−3).
- **Distributividad y linealidad.** Multiplicar x[n−k] por a h[k] + b g[k]
  separa la suma en a(x∗h) + b(x∗g). Se prueban (a,b) = (1,1) y (2,−3).
- **Invariancia a traslación.** Reemplazar x[n−k] por x[n−d−k] evalúa la
  salida en n−d. Para d = 2 se obtiene (0,0,400,196,4,3).
