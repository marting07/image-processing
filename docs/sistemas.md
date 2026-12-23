# Sistemas discretos · Etapa 7B

Un perfil horizontal permite leer el índice `n` como columna y una
muestra como intensidad. En esta práctica se avanza hacia la derecha.
«Pasado» significa columnas ya recorridas. Para reproducir los números
sin una imagen, usamos `x = (2, 5, 1)`.

El [motor](../image_processing/operations/systems.py) trabaja con tuplas
de reales finitos y longitud positiva N. Conserva los índices 0 a N−1.
Extiende con ceros fuera de ese intervalo y recorta **después de cada
operación**. Emplea `float` de Python, sin normalización ni cuantización.
Las [pruebas](../tests/test_systems.py) comparan exactamente los enteros y
las fracciones binarias pequeñas. Para sumas decimales en distinto orden
usan error absoluto ≤ 10⁻⁹ por muestra. Esta tolerancia vale para los
casos pequeños de la práctica.

Desde la raíz, con el entorno activado, ejecuta todos los casos con

```sh
python -B -m unittest tests.test_systems -v
```

Para repetir solo un apartado usa el nombre indicado en su **Ensayo**,
por ejemplo `python -B -m unittest tests.test_systems.SystemsTests.test_connections -v`.
Un desacuerdo basta para refutar una propiedad. Las coincidencias de la
práctica ilustran las demostraciones bajo las condiciones indicadas.

<a id="s31"></a>
## 3.1 Introducción

Un operador T transforma la entrada x en la salida y = T(x). Una ganancia
G(x)[n] = 2x[n] solo usa el presente. El acumulador P comienza con
P[−1] = 0 y añade x[n] al resultado anterior. Es la suma desde −∞ hasta n
para una entrada nula antes de cero. Tiene memoria. La primera diferencia
Δ resta la muestra anterior y toma x[−1] = 0.

**Ensayo `test_connections`.** En serie, P(x) = (2, 7, 8) y
Δ(P(x)) = (2, 7−2, 8−7) = x. En paralelo suma G(x) y Δ(x) para obtener
(4, 10, 2) + (2, 3, −4) = (6, 13, −2). Cambia solo la primera muestra
a 1. En n = 1 la ganancia sigue dando 10 y el acumulador baja de 7 a 6.

<a id="s311"></a>
## 3.1.1 Sistemas inversos

Si dos entradas distintas tienen la misma salida, una inversa tendría
que devolver dos valores distintos para un único argumento. En aritmética
real, multiplicar por R admite la inversa de ganancia 1/R cuando R ≠ 0.
El caso R = 0 hace constante la salida.

**Ensayo `test_inverse`.** Aplica `gain` con −2 y luego con −1/2.
La señal intermedia (−4, −10, −2) vuelve a (2, 5, 1). Compara las
entradas (260,) y (300,). Con ganancia cero ambas dan (0,).
Con `clip` entre 0 y 255 ambas dan (255,). El recorte pierde la
información de cuánto excedió la muestra el límite superior.

<a id="s312"></a>
## 3.1.2 Sistemas causales

Si dos entradas coinciden hasta n inclusive, las salidas de un sistema
causal también coinciden hasta n. La diferencia, el retardo, el
acumulador y la recurrencia de 3.3.3 solo consultan índices ≤ n con
igual condición inicial. La integral desde −∞ hasta t, cuando existe,
cumple el mismo criterio en tiempo continuo.

**Ensayo `test_causality`.** Compara (2, 5, 1) y (2, 5, 9) hasta n = 1.
Las cuatro operaciones conservan la igualdad del prefijo. Con
`shift(x, -1)` la salida en n = 1 lee la columna 2 y da 1 frente a 9.
Este anticipo exige conocer el futuro.

<a id="s313"></a>
## 3.1.3 Estabilidad

La estabilidad de entrada acotada y salida acotada (BIBO) exige una cota
para la salida de cada entrada acotada, incluso al prolongar la observación.
Si |x[n]| ≤ M, la desigualdad triangular da |Δx[n]| ≤ 2M. En cambio,
para x[n] = 1 desde n = 0, P(x)[n] = n+1 crece indefinidamente.
Una ventana fija por sí sola oculta ese crecimiento.

Los ejemplos de sucesiones requieren dos precisiones.

- Para obtener 1, 2, 3, 5, 8, 13 se fijan las dos primeras semillas y
  se suman los dos términos anteriores desde n = 2. Con historia nula
  y sin semillas se obtendrían ceros. La sucesión positiva crece al
  menos una unidad por paso. Esto describe una trayectoria concreta.
- En la suma de 1/k² desde k = 1, para k ≥ 2 se cumple
  1/k² ≤ 1/(k−1) − 1/k. Al sumar, los términos intermedios se cancelan
  y queda una cota 2 − 1/n. La suma crece y está acotada, por tanto
  converge. Que los incrementos tiendan a cero sería insuficiente.
  Por ejemplo, en la serie de 1/k cada bloque desde 2ʲ hasta 2ʲ⁺¹−1
  suma al menos 1/2.

**Ensayo `test_bounds`.** Alterna 3 y −3 para alcanzar 6 en magnitud
con Δ. Acumula unos durante 1, 8 y 64 pasos y comprueba las salidas
finales 1, 8 y 64. Repite con 64 términos de 1/k² y verifica que la
suma sigue por debajo de 2 y el último incremento es 1/4096.

<a id="s32"></a>
## 3.2 Invariancia en el tiempo

Sea D_d x[n] = x[n−d]. `shift_paths(T, x, d)` entrega T(D_d x) y
D_d(T(x)), en ese orden. En la recta entera, T es invariante si las
rutas coinciden para toda entrada y todo desplazamiento entero. Con una
ventana finita se pregunta si los operadores **conmutan con el
desplazamiento elegido**. El recorte intermedio puede cambiar la respuesta.

**Ensayo `test_shift`.** Para T(x)[n] = sen(x[n]), ambas rutas dan
sen(x[n−d]) dentro del soporte y cero en el relleno porque sen(0) = 0.
Prueba d = −4, −1, 0, 1 y 4. Con umbral inclusivo en 0 y retardo 1,
T(D₁x) = (1, 1, 1) y D₁(T(x)) = (0, 1, 1). El primer camino clasifica
el cero de relleno y el segundo inserta un cero después de clasificar.

<a id="s321"></a>
## 3.2.1 Linealidad

La superposición exige T(αx + βz) = αT(x) + βT(z) para cualesquiera
escalares y señales. Es esencial sacar los factores fuera de T.
Al restar dos muestras consecutivas de αx + βz, agrupamos los términos
de cada señal y obtenemos αΔx + βΔz. Una ley mx + b requiere b = 0,
pues T(0) debe valer cero. Con b = 0 la distributividad basta.

**Ensayo `test_superposition`.** Usa z = (3, −1, 0). La diferencia de
2x − z = (1, 11, 2) da (1, 10, −9), igual a 2Δx − Δz. Para el umbral
inclusivo en 3, dos entradas de 2 aportan 0 + 0 y su suma da 1.
Con T(u) = 2u + 1 se obtiene T(4) = 9 frente a 2T(2) = 10.

<a id="s33"></a>
## 3.3 Ejemplos

**Ensayo `test_four_cases`.** Toma z = (1, −1, 4) y compara T(2x − z)
con 2T(x) − T(z). Luego compara las dos rutas de retardo unitario de x.
La tabla resume los resultados con reposo inicial y borde cero.
Las secciones siguientes justifican cada clasificación.

| Operador | Lineal | Conmuta con D₁ | Causal | Cota para entrada de magnitud ≤ M |
| --- | --- | --- | --- | --- |
| Primera diferencia | Sí | Sí | Sí | 2M |
| Suma de dos muestras consecutivas | Sí | Sí | Sí | 2M |
| Recurrencia con factor 1/4 | Sí | Sí | Sí | 4M/3 |
| Matriz que repite x[0] | Sí | No | Sí | M |

<a id="s331"></a>
## 3.3.1 Primera diferencia

Con paso h, el cociente hacia atrás es (x(t) − x(t−h))/h.
Para h = 1 se obtiene Δ. Tanto al retardar la entrada como al retardar
la diferencia resulta x[n−d] − x[n−d−1]. Para d ≥ 0 las muestras
descartadas a la derecha nunca hacen falta antes del final de la ventana.

**Ensayo `test_difference`.** Δx = (2, 3, −4). Con d = 1 ambas rutas
dan (0, 2, 3). Con d = −1 dan (5, −4, −1) y (3, −4, 0). Al anticipar
antes de diferenciar se pierde el 2 inicial. Al anticipar después,
la diferencia que habría seguido al último dato ya quedó fuera.

<a id="s332"></a>
## 3.3.2 Suma con límite móvil y suma acumulada

Separa el ancho de la ventana del desplazamiento de prueba d. En el
ejemplo de los apuntes, el límite inferior n−L se mueve con n.
`moving_sum(x, L)` incluye L+1 términos, desde n−L hasta n. Al retardar x
y sustituir j = k−d en la suma, los extremos pasan a n−d−L y n−d.
Es la salida retardada. Cada término depende del presente o del pasado,
la suma distribuye sobre combinaciones lineales y la cota es (L+1)M.

En `accumulate(x, start=s)` el extremo inferior s es fijo. Tras el mismo
cambio de variable queda s−d para la entrada retardada, frente a s
para la salida retardada. Se considera cero toda suma vacía. Para s = 0
y d ≥ 0 las muestras adicionales tienen índices negativos y valen cero.
Para s > 0 se pueden recuperar datos que la suma original había excluido.

**Ensayo `test_lower_limit`.** Con L = 1 calcula (2, 7, 6) y con s = 0
calcula (2, 7, 8). Para cada operador, las dos rutas con d = 1 dan
(0, 2, 7). Cambia a s = 1. Sumar después de retardar produce (0, 2, 7).
Retardar la suma (0, 5, 6) produce (0, 0, 5).

<a id="s333"></a>
## 3.3.3 Recurrencia y serie geométrica

Con y[−1] = c, sustituir repetidamente y[n] = x[n] + y[n−1]/4 da

```text
y[n] = c / 4^(n+1) + Σ(k=0..n) x[n−k] / 4^k
```

Para n = 0 se obtiene x[0] + c/4. Dividir la expresión anterior por 4
e incorporar x[n] incrementa en uno cada exponente previo y añade el
término k = 0. Con c = 0, la suma ponderada distribuye sobre combinaciones
lineales. Para un retardo d ≥ 0 solo sobreviven los términos con k ≤ n−d,
que dan la salida retardada. Los pesos suman como máximo 1/(1−1/4) = 4/3.
Con c fijo distinto de cero se añade una respuesta libre, incluso con
entrada nula. La transformación es afín y falla la conmutación con D₁.

**Ensayo `test_recurrence`.** Compara `recurrence` y `geometric_sum`
sobre (0.1, 2.7, −1.3, 0, 1) con c = 0, 4 y −0.1. La primera usa una
pasada y la segunda suma cada expansión por separado, con coste cuadrático.
Para c = 4 y entrada (0, 0) las rutas de retardo dan (1, 1/4) y (0, 1).

Con reposo inicial conviene distinguir el impulso pedido en el enunciado
del impulso usado en la tabla de los apuntes.

| Entrada | y[0] | y[1] | y[2] | y[3] |
| --- | ---: | ---: | ---: | ---: |
| δ[n−1], enunciado | 0 | 1 | 1/4 | 1/16 |
| δ[n], tabla | 1 | 1/4 | 1/16 | 1/64 |

<a id="s334"></a>
## 3.3.4 Matriz y desplazamiento

Para una matriz A cuadrada, cada fila forma una suma ponderada y por
distributividad A(αx + βz) = αAx + βAz. La conmutación para toda entrada
exige AD_d = D_d A. El desplazamiento actúa en las columnas al multiplicar
por la derecha y en las filas al multiplicar por la izquierda.

```text
(AD_d)[i,j] = A[i,j+d]      (D_d A)[i,j] = A[i−d,j]
```

Las posiciones exteriores valen cero. Para d = 1 se necesitan ceros
sobre la parte estrictamente superior y valores constantes a lo largo
de cada diagonal inferior, incluida la principal. `commutes` compara las
entradas exactamente porque solo copia valores e inserta ceros.
La igualdad de filas propuesta en los apuntes ni basta ni es necesaria.

**Ensayo `test_commutation`.** Multiplica las siguientes matrices por
D₁x = (0, 2, 5) y contrasta con retardar el producto por x.

```text
    [ 1  0  0 ]       [ 1  0  0 ]
A = [−1  1  0 ]   B = [ 1  0  0 ]
    [ 0 −1  1 ]       [ 1  0  0 ]
```

A implementa Δ y da (0, 2, 3) por ambas rutas. B repite la muestra
inicial, de modo que BD₁x = (0, 0, 0) y D₁Bx = (0, 2, 2). Cada fila de B
solo consulta x[0] y la salida queda acotada por M. La prueba también
usa la identidad y la traspuesta de A con d de −3 a 3. Contrasta el
criterio por índices con aplicar ambas rutas a cada vector de la base
canónica. Por linealidad, así se comprueban todas las columnas de ambos
productos.
