# 9E · De las frecuencias a la estimación de una señal

Para repetir los cinco experimentos de los apartados 7.11.1–7.11.5 (pp. 167–170),
ejecuta desde la raíz con el entorno del proyecto activo

```sh
python -B -m unittest discover -s tests -p test_probability.py -v
```

Las [pruebas](../tests/test_probability.py) usan el
[motor de probabilidad](../image_processing/operations/probability.py)
con datos sintéticos y aritmética escalar. Los conteos se comparan exactamente.
Usamos una tolerancia absoluta de 10⁻⁹ para la normalización de las probabilidades
previas y los cálculos de referencia de Bayes y de la log-verosimilitud.

## 7.11.1 Eventos

En la figura 7.27 cada entero del 1 al 7 tiene el mismo peso.
A contiene los números del 1 al 4 y B los del 3 al 7.
Al repartirlos en cuatro regiones disjuntas obtenemos esta tabla de conteos.

| | B | Fuera de B | Total |
| --- | ---: | ---: | ---: |
| A | 2 (3, 4) | 2 (1, 2) | 4 |
| Fuera de A | 3 (5, 6, 7) | 0 | 3 |
| Total | 5 | 2 | 7 |

Introduce las celdas por filas con `events(2, 2, 3, 0)`. Dividir cada conteo
por N da las frecuencias relativas. La suma es (2 + 2 + 3 + 0)/7 = 1.
Los márgenes dan P(A) = 4/7 y P(B) = 5/7. La primera celda da
P(A ∩ B) = 2/7. Se rechazan conteos negativos, no enteros o una tabla vacía.

## 7.11.2 Condicionales

Al restringir el universo a B quedan cinco posibilidades. Dos están en A.
Por eso P(A | B) = P(A ∩ B)/P(B) = 2/5. Al restringirlo a A quedan cuatro,
de modo que P(B | A) = 2/4 = 1/2. Comprueba ambos sentidos con la tabla
anterior. Cambia a `events(0, 2, 0, 1)`. Ahora B está vacío y P(A | B)
queda indefinida (`None`), mientras que P(B | A) vale cero.

## 7.11.3 Independencia

Si conocer B conserva la probabilidad de A, multiplicar por P(B) da
P(A ∩ B) = P(A)P(B). Esta igualdad también sirve para eventos de probabilidad
cero. El motor compara los enteros n(A ∩ B)·N y n(A)·n(B).

- En la figura 7.27 los productos son 14 y 20. Los eventos son dependientes.
- Con `events(2, 1, 4, 2)` ambos productos valen 18. La conjunta es
  2/9 = (3/9)(6/9) y las dos condicionales coinciden con sus marginales.

## 7.11.4 Bayes

Para hipótesis disjuntas y exhaustivas Bᵢ, sumar los pesos
wᵢ = P(Bᵢ)P(A | Bᵢ) da la evidencia P(A). Dividir cada peso por
la evidencia da P(Bᵢ | A). Usa B y su complemento en la figura 7.27.
Fuera de B ambos elementos pertenecen a A, así que la segunda
verosimilitud vale 1.

```python
from image_processing.operations.probability import bayes

print(bayes((5/7, 2/7), (2/5, 1)))
print(bayes((0.5, 0.3, 0.2), (0.2, 0.5, 0)))
```

Los pesos del primer caso son 2/7 y 2/7. Al dividir por 4/7 recuperamos
(0.5, 0.5). En el segundo caso, (0.10, 0.15, 0) da (0.4, 0.6, 0).
Las dos distribuciones suman uno. El motor admite hipótesis de peso cero.
Resta el mayor logaritmo de los pesos antes de exponenciar para conservar
evidencias diminutas. Si todos los pesos son cero, lanza `ValueError`.

## 7.11.5 ML y MAP

Supón mediciones independientes gᵢ de **una misma media** μ con ruido
normal de varianza conocida σ² > 0. Tomar logaritmos convierte el producto
de densidades en una suma y conserva el máximo.

```text
ℓ(μ) = −N/2 log(2πσ²) − Σ(gᵢ − μ)²/(2σ²)
ℓ′(μ) = (Σgᵢ − Nμ)/σ²
ℓ″(μ) = −N/σ² < 0
```

Al anular la primera derivada obtenemos la media muestral, el estimador de
máxima verosimilitud (ML). Con una distribución previa normal de media m
y varianza τ² > 0, el logaritmo de la posterior añade −(μ − m)²/(2τ²)
y una constante. Anular su derivada da el máximo a posteriori (MAP),
(Nτ²·ML + σ²m)/(Nτ² + σ²).

```python
from image_processing.operations.probability import gaussian_estimate, log_likelihood

g = (1, 2, 6)
print(gaussian_estimate(g, 0.5, 0, 0.5))
grid = [i / 4 for i in range(-4, 25)]
print(max(grid, key=lambda x: log_likelihood(g, x, 0.5)))
print(max(grid, key=lambda x: log_likelihood(g, x, 0.5) - x*x))
```

El barrido de −1 a 6 en pasos de 0.25 reproduce **ML = 3 y MAP = 2.25**.
En μ = 3 la suma de cuadrados es 14 y ℓ(3) = −1.5 log(π) − 14.
La información previa desplaza el máximo hacia cero.

### De la media común a la ecuación 7.43

En los apuntes cada posición tiene su propio parámetro fᵢ. Con σ² = 1/2,
la log-verosimilitud es una constante menos Σ(fᵢ − gᵢ)². El ML sin
restricciones devuelve la señal observada, aquí (1, 2, 6). En la ecuación
7.43 la información previa penaliza diferencias entre vecinos. La posterior
es proporcional a exp(−U), por lo que **maximizar** la posterior equivale a
**minimizar** la energía de membrana

```text
U(f) = Σ(fᵢ − gᵢ)² + λ Σ(fᵢ − fᵢ₋₁)².
```

Por ejemplo, con λ = 1 y solo los dos enlaces interiores, U(1, 2, 6) =
0 + 1 + 16 = 17. Para (2, 3, 4) baja a 6 + 1 + 1 = 8.
El ejemplo muestra el efecto de suavizar sin afirmar que esta segunda señal
sea el mínimo. El borde periódico añadiría también el enlace entre extremos.
