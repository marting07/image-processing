# Etapa 8B · Identidades de Fourier

<a id="s55"></a>
## 5.5 · Convención y experimento

Trabajamos con N muestras complejas finitas, N ≥ 1. El origen está en el
primer elemento. Tomamos un periodo de índices 0 a N−1, con índices circulares
salvo en la suma continua de 5.5.11. Sean j² = −1 y W = exp(−j2π/N).

- Directa sin normalizar, `X[k] = Σₙ x[n] W^(nk)`.
- Inversa, `x[n] = Σₖ X[k] W^(−nk) / N`.

Al sustituir la directa en la inversa aparece Σₖ W^((m−n)k). Si m y n
coinciden módulo N hay N unos. En otro caso la suma geométrica se anula
porque su razón elevada a N vale 1. De ahí la división por N. Para N = 4
la directa del impulso en el origen da cuatro unos y la inversa de ese mismo
impulso da cuatro cuartos ([prueba](../tests/test_fourier_identities.py#L20)).

Desde la raíz, con el entorno de Python activado, ejecutar el siguiente
experimento para **todos** los apartados. La primera tupla contiene el cálculo
directo y la segunda la predicción de la identidad, salvo en la derivada,
donde la segunda aproxima la primera. Se mide el módulo de la diferencia
compleja en doble precisión, antes de redondear o centrar.

```bash
python -B -m unittest discover -s tests -p test_fourier_identities.py -v
python -B - <<'PY'
from image_processing.operations.fourier_identities import IDENTITIES, identity
for key in IDENTITIES:
    a, b = identity(key, (1, 2, 3, 4))
    print(key, a, b, max(abs(u-v) for u, v in zip(a, b, strict=True)))
PY
```

La referencia común es x = (1, 2, 3, 4), X = (10, −2+2j, −2, −2−2j).
Para las operaciones binarias usamos y = (1, 2j, −1, 0), truncada o completada
con ceros según N. Los resultados indicados coincidieron con las predicciones
a 10⁻⁹ absolutos, salvo la derivada, a 10⁻⁸ para este ejemplo.
El [motor de identidades](../image_processing/operations/fourier_identities.py)
usa la [DFT](../image_processing/operations/fourier.py) y la
[convolución directa de 7C](../image_processing/operations/sequence_filter.py).

<a id="s551"></a>
## 5.5.1 · Periodicidad

Sustituir k por k+N multiplica cada sumando por exp(−j2πn) = 1.
Comparar el índice 1 con el 5 da −2+2j en ambos. La segunda suma evalúa
la exponencial con k+N explícito, sin reducir el índice previamente.
[Prueba de periodicidad](../tests/test_fourier_identities.py#L31).

<a id="s552"></a>
## 5.5.2 · Linealidad

Distribuir cada producto por W^(nk) permite sacar a y b de la suma incluso
si son complejos. Para a = 1+2j y b = −j, la continua de ax+by resulta
(1+2j)·10 − j·2j = 12+20j.
[Prueba de combinación compleja](../tests/test_fourier_identities.py#L34).

<a id="s553"></a>
## 5.5.3 · Retardo circular

En x[n−d] hacer m = n−d permuta un periodo y deja W^(dk) fuera de la suma.
El módulo se conserva y la fase cambia −2πdk/N donde X[k] ≠ 0.
Para d = 3 la señal es (2, 3, 4, 1) y el coeficiente 1 vale −2−2j.
Repetir con `identity("5.5.3", (1,2,3,4), delay=-1)` da lo mismo.
[Prueba de retardos enteros](../tests/test_fourier_identities.py#L37).

<a id="s554"></a>
## 5.5.4 · Desplazamiento en frecuencia

Multiplicar x[n] por exp(j2π·2n/N) combina los exponentes en W^(n(k−2)).
El desplazamiento entero conserva la rejilla. Buscar el 10 de la continua
en la casilla 2 y el antiguo coeficiente 2 en la casilla 0, donde se obtiene −2.
[Prueba de modulación](../tests/test_fourier_identities.py#L47).

<a id="s555"></a>
## 5.5.5 · Conjugación

Conjugar X[−k] cambia el signo del exponente y conjuga cada muestra.
Así se obtiene la directa de conj(x). Para distinguir los dos cambios ejecutar
`identity("5.5.5", (0,1j,0,0))`. Ambos lados dan (−j, −1, j, 1).
[Prueba compleja](../tests/test_fourier_identities.py#L50).

<a id="s556"></a>
## 5.5.6 · Inversión temporal

Con m = −n, W^(nk) pasa a W^(m(−k)). El origen queda fijo.
El ejemplo produce (1, 4, 3, 2) en tiempo y (10, −2−2j, −2, −2+2j)
en frecuencia. Invertir la lista completa movería el origen.
[Prueba de inversión](../tests/test_fourier_identities.py#L53).

<a id="s557"></a>
## 5.5.7 · Escalamiento temporal

Sustituir an en la inversa de x y tomar la directa agrupa los tonos p que
satisfacen ap ≡ k módulo N. La suma interior vale N o cero por ortogonalidad
y cancela el 1/N. El resultado es la suma de X[p] sobre esas soluciones.

- **5.5.7** elige el menor a ≥ 2 coprimo con N. Cada casilla recibe un tono
  p = a⁻¹k módulo N. Para N = 5 y a = 2, ejecutar la identidad con
  (1, 2, 3, 4, 5) da los índices espectrales (0, 3, 1, 4, 2).
  [Prueba de permutación](../tests/test_fourier_identities.py#L57).
- **5.5.7b** usa el menor divisor a ≥ 2 para N > 1. Con N = 4, a = 2,
  (1, 3, 1, 3) produce (8, 0, −4, 0). Las posiciones impares de la entrada
  se pierden. Si se conserva solo un periodo corto de N/a muestras tras
  diezmar, su DFT vale la suma de los a tonos dividida por a, pues repetir
  ese periodo a veces multiplica sus coeficientes por a. Para N = 1 ambas
  opciones conservan la única muestra y no hay solapamiento.
  [Prueba con pérdida de información](../tests/test_fourier_identities.py#L63).
- **Inserción de ceros** de los apuntes. Al ampliar a M = aN se coloca
  z[an] = x[n] y cero en el resto. El cociente an/M = n/N deja X[k mod N].
  Con a = 2 la DFT de (1, 0, 2, 0, 3, 0, 4, 0) contiene dos copias de X.
  [Prueba de longitud ampliada](../tests/test_fourier_identities.py#L67).

<a id="s558"></a>
## 5.5.8 · Convolución circular

En la DFT de Σₘ y[m] x[n−m], intercambiar sumas y fijar r = n−m
separa W^((r+m)k) en dos factores. Cada suma cubre un periodo completo.
En el ejemplo, la primera muestra convolucionada es 1 + 8j − 3 y la suma
de todas da 10·2j = 20j. El producto X[k]Y[k] no requiere un factor adicional.
[Prueba de convolución](../tests/test_fourier_identities.py#L72).

<a id="s559"></a>
## 5.5.9 · Multiplicación

Sustituir y por su inversa en la DFT de xy deja Σₚ Y[p] X[k−p] / N.
Con x e y del ejemplo se multiplica punto a punto para obtener (1, 4j, −3, 0).
En k = 1 la convolución espectral da 32 y al dividir por cuatro se obtiene 8.
[Prueba del factor de escala](../tests/test_fourier_identities.py#L75).

<a id="s5510"></a>
## 5.5.10 · Diferencia temporal

Restar el retardo unitario de la señal multiplica X[k] por 1−W^k.
El primer término resta la última muestra por periodicidad. Así
(−3, 1, 1, 1) da (0, −4, −4, −4). La continua se anula para cualquier x.
[Prueba con rampa y constante](../tests/test_fourier_identities.py#L78).

<a id="s5511"></a>
## 5.5.11 · Diferencia y derivada en frecuencia

**5.5.11** resta dos casillas adyacentes como en los apuntes. Por modulación,
la DFT de (1−W^(−n))x[n] es X[k]−X[k−1]. La casilla 0 resta X[3] y da
12+2j. [Prueba de diferencia circular](../tests/test_fourier_identities.py#L82).

**5.5.11b** toma solo las muestras n = 0,…,N−1, con ceros fuera. La suma
S(ω) = Σₙ x[n] exp(−jωn) está definida para cualquier ω en radianes por
muestra. Derivar término a término introduce −jn. En ω = 2πk/N se obtiene
la DFT de −jnx[n]. Compararla con (S(ω+h)−S(ω−h))/(2h), h = 10⁻⁵.
La diferencia centrada tiene error de truncamiento de orden h² y la resta
amplifica el redondeo al reducir h. En cero se obtiene −20j, con error
máximo en las cuatro casillas menor que 3·10⁻⁹. Para el perfil de 16 muestras
usamos 10⁻⁴ por el aumento de Σₙ n³|x[n]| en el error de truncamiento.
[Prueba de derivada continua](../tests/test_fourier_identities.py#L85).

<a id="s5512"></a>
## 5.5.12 · Simetría hermítica

Para x real, conj(x) = x implica X[k] = conj(X[−k]) por 5.5.5. El motor
extrae la parte real si recibe muestras complejas. La magnitud y la parte
real son pares. La parte imaginaria es impar y la fase cambia de signo
módulo 2π donde la amplitud es distinta de cero. Si 2k ≡ 0 módulo N, X[k]
es real. Se observan 10 en continua y −2 en N/2. Para N impar solo se fija
el origen. Combinando con 5.5.6, una entrada real par tiene espectro real
y una impar tiene espectro imaginario puro. Probar (0, 1, 0, 1) y
(0, 1, 0, −1) da respectivamente (2, 0, −2, 0) y (0, −2j, 0, 2j).
[Prueba de simetrías](../tests/test_fourier_identities.py#L89).

<a id="s5513"></a>
## 5.5.13 · Relación de Parseval

Expandir Σₖ X[k]conj(X[k]) deja la misma suma geométrica de 5.5.
Solo sobreviven los productos con índices iguales, cada uno N veces.
Las dos tuplas unitarias muestran 1+4+9+16 = (100+8+4+8)/4 = 30.
[Prueba de energía real y compleja](../tests/test_fourier_identities.py#L102).

<a id="s5514"></a>
## 5.5.14 · Resumen de propiedades

Usar la directa sin escala y la inversa dividida por N en toda la tabla.
El símbolo ⊛ indica convolución circular de N muestras.
La [prueba de conjunto](../tests/test_fourier_identities.py#L106) contrasta
las 15 opciones con (2j,), (2j, 3, −j, 4, 2) y la rampa de 0 a 255
en pasos de 17. Las 45 comparaciones cumplen las tolerancias anteriores.

| Operación y prueba | Resultado | Condición |
| --- | --- | --- |
| [Periodicidad](#s551) | X[k+N] = X[k] | k entero |
| [Linealidad](#s552) | aX+bY | a, b complejos |
| [Retardo](#s553) | W^(dk) X[k] | d entero |
| [Modulación](#s554) | X[k−r] | r entero |
| [Conjugación](#s555) | conj(X[−k]) | Entrada compleja admitida |
| [Inversión](#s556) | X[−k] | Origen fijo |
| [Escala](#s557) | Σ X[p] | ap ≡ k módulo N |
| [Convolución](#s558) | XY | Borde periódico |
| [Producto](#s559) | (X ⊛ Y)/N | Igual longitud |
| [Diferencia temporal](#s5510) | (1−W^k)X[k] | Paso unitario |
| [Diferencia espectral](#s5511) | X[k]−X[k−1] | Paso de una casilla |
| [Derivada espectral](#s5511) | DFT de −jnx[n] | Soporte finito, ω continua |
| [Simetría](#s5512) | X[k] = conj(X[−k]) | x real |
| [Parseval](#s5513) | Energía espectral / N | Módulos al cuadrado |
