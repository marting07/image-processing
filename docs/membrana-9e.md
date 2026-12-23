# Membrana 9E · De los resortes al algoritmo 6

En §7.11 de los apuntes de Félix Calderón (pp. 167–174), cada muestra
estimada $f_i$ se conecta a la observación $g_i$ mediante un resorte de
rigidez unitaria y a sus vecinas mediante resortes de rigidez $λ ≥ 0$
(fig. 7.28). Para un conjunto de conexiones $E$ se minimiza

$$
U(f) = D(f)+λ S(f), \qquad
D(f)=\sum_i(f_i-g_i)^2, \qquad
S(f)=\sum_{(i,j)\in E}(f_i-f_j)^2.
$$

La fidelidad $D$ mide cuánto se cambia la entrada. La penalización $S$
crece con los saltos. La verosimilitud gaussiana de varianza 1/2 con
errores independientes es proporcional a $e^{-D}$. Por máxima verosimilitud,
$f=g$ si hay una observación por incógnita. Con el factor previo $e^{-λS}$,
maximizar la posterior de (7.43) equivale a minimizar $U$ (MAP).
El factor previo por sí solo deja libre el nivel constante. La fidelidad
hace que el mínimo sea único, pues para cualquier perturbación no nula
$v$ la curvatura es $2(\sum_i v_i^2 + λ S(v))>0$.

## Cadena libre y anillo periódico

En una cadena hay una conexión por cada par consecutivo. En (7.44),
el término del resorte derecho al derivar es $-2λ(f_{i+1}-f_i)$.
Así, después de dividir entre dos, la ecuación interior queda

$$
(1+2λ)f_i-λf_{i-1}-λf_{i+1}=g_i.
$$

En los extremos libres solo hay un vecino. La primera fila es
$(1+λ)f_0-λf_1=g_0$ y la última es su reflejo. El [motor 1D](../image_processing/operations/membrane_signal.py)
resuelve la matriz tridiagonal de la p. 171 por Thomas en tiempo lineal.
Partiendo de $d=1$, el pivote es $d+λ$ y el multiplicador positivo para
sumar la fila actual a la siguiente es $r=λ/(d+λ)$. Se actualiza
$d$ a $1+rd$, equivalente a $1+λ-λ^2/(d+λ)$ con menor cancelación.
El último pivote vale $d$. La sustitución hacia atrás recupera la señal.

La DFT de §7.11.6 supone una conexión adicional entre el último punto y
el primero. Los desplazamientos circulares aportan factores conjugados
$e^{±2πik/N}$. Su suma da el coseno y se obtiene

$$
L_k=2-2\cos(2πk/N)=4\sin^2(πk/N), \qquad
H_k=1/(1+λL_k), \qquad F_k=H_k G_k.
$$

La ganancia se guarda en orden natural desde $k=0$. Se usa la forma con
seno y se reflejan las frecuencias para mantener la simetría. La
[transformada manual](../image_processing/operations/fourier.py) usa
FFT en potencias de dos y DFT directa en las demás longitudes. La directa
tiene signo negativo y la inversa divide por $N$. Se toma la parte real
en doble precisión. Con dos muestras el anillo aporta dos conexiones
entre los mismos puntos. Con una muestra las diferencias son cero.

## Experimento de borde y respuesta en frecuencia

Desde la raíz del proyecto y con el entorno activado, ejecutar

```python
from image_processing.operations.membrane_signal import signal_study

g = (1, 0, 0, 0)
for weight in (1, 1000):
    study = signal_study(g, weight)
    print(weight, study.gain, study.free_residual, study.periodic_residual)
    for start, f in ((1, study.free), (0, study.periodic)):
        D = sum((f[i] - g[i]) ** 2 for i in range(4))
        S = sum((f[i] - f[i-1]) ** 2 for i in range(start, 4))
        print(f, D, S, D + weight * S)
```

Para $λ=1$, la solución libre es $(13,5,2,1)/21$ y la periódica es
$(7,3,2,3)/15$. La última muestra del anillo recibe el impulso directamente
a través de la conexión de cierre. La comprobación espacial mide
$\max_i |f_i-g_i+λ\sum_{j\sim i}(f_i-f_j)|$ con los vecinos de cada
modelo. En las cuatro ejecuciones fue inferior a $4·10^{-14}$.

| Borde | λ | U(g) | D(f) | S(f) | U(f) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Libre | 1 | 1 | 0.213152 | 0.167800 | 0.380952 |
| Periódico | 1 | 2 | 0.382222 | 0.151111 | 0.533333 |
| Libre | 1000 | 1000 | 0.748254 | 8.72381e−7 | 0.749126 |
| Periódico | 1000 | 2000 | 0.749375 | 3.12219e−7 | 0.749688 |

Comparar $U(g)$ con $U(f)$ en cada fila. Al cambiar el peso también
cambia el objetivo. Para estudiar el efecto de la suavidad, comparar
$S$ y $D$ por separado. La continua siempre pasa con ganancia uno y
ambas soluciones tienden a la media 0.25 al crecer $λ$. Las figuras
7.29 y 7.30 se pueden contrastar en cuatro frecuencias con las ganancias
$(1,1/3,1/5,1/3)$ y $(1,1/2001,1/4001,1/2001)$ respectivamente.
Para ver el estrechamiento con más resolución, usar
`signal_study((1,) + (0,) * 1023, weight).gain` y recorrer los índices
0 a 512 desde la continua hasta Nyquist.

Las [pruebas](../tests/test_membrane_signal.py) comprueban también la
media, pesos nulos, longitudes impares, constantes y entradas inválidas.
La tolerancia absoluta para muestras y energía es $10^{-9}$. Ejecutar
`python -B -m unittest discover -s tests -p 'test_membrane_signal.py' -v`.

## Imagen periódica y algoritmo 6

Para $N$ filas y $M$ columnas se suman los cuadrados de las diferencias
con la fila anterior y con la columna anterior, tomando índices módulo
$N$ y $M$ respectivamente. Cada píxel interviene también en las dos
diferencias siguientes. En la derivada de la p. 173 el vecino derecho
aporta $-2λ(f_{n,m+1}-f_{n,m})$, con el mismo orden que el inferior.
Por tanto, en cada posición se cumple

$$
f_{n,m}-g_{n,m}+λ(4f_{n,m}-f_{n-1,m}-f_{n+1,m}-f_{n,m-1}-f_{n,m+1})=0.
$$

Los dos desplazamientos verticales usan la misma longitud $N$ y los
horizontales usan $M$. Al transformar se obtiene

$$
L_{k,l}=4-2\cos(2πk/N)-2\cos(2πl/M), \qquad
H_{k,l}=1/(1+λL_{k,l}).
$$

El [algoritmo 6 en 2D](../image_processing/operations/membrane.py)
calcula $G$ por DFT, multiplica cada coeficiente por $H$ sin desplazar
la continua y aplica la inversa con factor $1/(NM)$. El residuo se
evalúa sobre la solución real antes de cuantizar. Un tablero alternante
de dimensiones pares tiene $L=8$ en su componente de máxima frecuencia,
lo que predice una ganancia $1/(1+8λ)$.

En [Wiener](laboratorio-9c.md) intervienen la respuesta de la degradación
y una penalización constante o cuadrática en el laplaciano. Aquí el modelo de observación
es identidad y la penalización de primeras diferencias determina la
atenuación por frecuencia. El peso controla el coste de los saltos y
una imagen ya desenfocada puede perder aún más detalle.
