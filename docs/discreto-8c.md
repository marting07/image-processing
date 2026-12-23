# Muestreo discreto · 8C

Desde la raíz del proyecto, con el entorno activo, ejecuta los
[controles sintéticos](../tests/test_sampling.py) del
[motor de muestreo](../image_processing/operations/sampling.py).

```sh
python -B -m unittest discover -s tests -p test_sampling.py -v
```

Cada caso compara muestras o coeficientes complejos en doble precisión,
sin cuantizar, con tolerancia absoluta de 10⁻⁹ y relativa cero. Los índices
y pulsos se comparan exactamente. La [DFT](../image_processing/operations/fourier.py)
usa signo negativo, continua en cero e inversa dividida por la longitud.

<a id="s59"></a>
## 5.9 · Qué se suma al diezmar

En la figura 5.11, $x(t)=\cos(15\pi t)$ tiene 7,5 ciclos/s. Con un
intervalo $T_m$ en segundos, la muestra $n$ vale $\cos(15\pi T_m n)$.
En `test_table_5_4` comprueba los pasos π/9 y 0,01 s y después reproduce
la figura 5.12 variando la tasa de `tone(7.5, 150 / step, 0, 100)`.
Con $N$ fijo, $k_0=NfT_m$ cuenta los ciclos en la ventana. Si es entero,
las exponenciales del coseno aportan $N/2$ cada una en $\pm k_0$ módulo
$N$. Si es fraccionario aparece [fuga espectral](pares-8b.md).

| Paso en unidades de 1/150 s | 2 | 4 | 6 | 8 | 10 | 12 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ciclos en 100 muestras | 10 | 20 | 30 | 40 | 50 | 60 |
| Índices con energía | 10, 90 | 20, 80 | 30, 70 | 40, 60 | 50 | 60, 40 |
| Módulo por línea | 50 | 50 | 50 | 50 | 100 | 50 |

Ahora mantén la duración y reduce la cantidad de muestras. Para un periodo
real de $N=ML$ muestras, `decimate` toma $y[m]=x[Mm+d]$ con $0\le d<M$.
Al insertar la DFT inversa de $x$ en la DFT de $y$, la suma sobre $m$ de
$e^{2\pi i(r-k)m/L}$ vale $L$ si $r=k\pmod L$ y cero en otro caso. Queda

$$
Y[k]=\frac{1}{M}\sum_{q=0}^{M-1}
X[k+qL] e^{2\pi i(k+qL)d/N}.
$$

La fase tiene signo positivo porque el primer índice leído es $d$. Se suman
coeficientes complejos. El prefiltro ideal conserva solo los índices
$2M\min(r,N-r)<N$, equivalentes a $|f|<1/(2M)$ ciclos por muestra original.
Se invierte la DFT en la malla original antes de extraer las muestras.
La simetría conjugada garantiza una señal real salvo redondeo. El borde
es periódico, por lo que un salto entre extremos de un perfil también
contribuye al espectro. El filtro puede producir oscilaciones cerca de saltos.

En `test_prefilter_before_folding`, suma dos cosenos unitarios de 5 y 27
ciclos en 128 muestras. Con $M=4$ y $d=0$, el índice 27 equivale a −5 en
la salida de 32 muestras. En el índice 5 se leen los siguientes valores.

| Medida | Entrada | Diezmada | Prefiltrada y diezmada |
| --- | ---: | ---: | ---: |
| Módulo de la DFT | 64 | 32 | 16 |
| Amplitud del coseno, dos veces el módulo dividido por la longitud | 1 | 2 | 1 |

El prefiltro descarta el tono de 27 ciclos antes de que se confunda con el
de 5. Una vez sumados, la salida sola no identifica las dos contribuciones.
En `test_folding_with_offset`, usa $x[n]=(n^2+5n)\bmod 19$ y compara
ambas DFT con la suma anterior para todos los desplazamientos de 2, 4 y 8.
El máximo error absoluto observado fue $1.93\times10^{-13}$.
`test_strict_cutoff_and_odd_length` controla la exclusión del límite,
una salida impar y el caso de una sola muestra.

<a id="s591"></a>
## 5.9.1 · La fase en el límite de Nyquist

Para señales de banda base hasta $B$ Hz, exigir $N B T_m<N/2$ da
$f_s=1/T_m>2B$. La desigualdad estricta garantiza separación incluso
cuando hay una componente en el extremo de la banda. Prueba en
`test_nyquist_phase` un coseno de 7,5 Hz, 100 muestras y fases
$\varphi=0,\pi/3,\pi/2$.

| Tasa en muestras/s | Predicción comprobada |
| ---: | --- |
| 30 | Los índices 25 y 75 contienen $50e^{i\varphi}$ y su conjugado. |
| 15 | Las muestras valen $(-1)^n\cos\varphi$. El índice 50 vale 100, 50 o 0 según la fase. |
| 12,5 | El coseno de 5 Hz con fase $-\varphi$ da las mismas muestras. |

En el límite, la parte proporcional a $\sin(\pi n)$ desaparece. Para
π/2 el máximo absoluto medido fue $8.77\times10^{-14}$. Por debajo del
límite, reemplazar $f$ por $f_s-f$ e invertir la fase conserva el coseno
por periodicidad y paridad. La figura 5.13 ilustra el submuestreo, aunque
los periodos impresos de 1333,33 y 28, en las mismas unidades, satisfacen
$2T_m<T_0$. El control de 12,5 muestras/s sí incumple esa condición.

<a id="s592"></a>
## 5.9.2 · Tren de impulsos y réplicas

Sea $N=QT$ con $T$ entero positivo. Para impulsos de valor uno en
$n=d+mT$, con $m=0,\ldots,Q-1$, la DFT es

$$
P[k]=e^{-2\pi i k d/N}\sum_{m=0}^{Q-1}e^{-2\pi i k m/Q}.
$$

La suma geométrica se anula salvo en múltiplos de $Q$, donde suma $Q$
unos. En `test_pulse_spacing_scale_and_shift` reproduce la figura 5.14
con `pulse_train(150, 6)`. Hay 25 pulsos y seis líneas de módulo 25
en 0, 25, 50, 75, 100 y 125. El valor unitario correspondería a dividir
por el número de pulsos. Cambia $d$ a 1 y 5 para verificar el signo de
la fase sin cambiar los módulos.

Para la figura 5.15, `test_gaussian_replicas` usa la distancia circular
al origen $a=\min(n,150-n)$ y $g[n]=e^{-(a/10)^2/2}$. Se interpreta
σ = 10 como desviación típica en muestras y se fija el pico en uno.
Al multiplicar por el tren con $d=0$ se conservan los 150 lugares y se
rellenan los huecos con ceros. Por la propiedad de multiplicación de 5.5.9,

$$
\operatorname{DFT}(g p)[k]=\frac{(G*_{N}P)[k]}{N}
=\frac{1}{6}\sum_{j=0}^{5} G[(k-25j)\bmod 150].
$$

La continua medida fue 4,177714 y el error máximo frente a la suma de
réplicas fue $3.11\times10^{-15}$. El resultado equivale a repetir seis
veces la DFT de las 25 muestras extraídas. Para una banda estricta de
semiancho $k_b$ se necesita $2k_b<N/T$ para dejar espacio entre copias.
La gaussiana tiene colas, así que esta comparación verifica la suma de
réplicas sin atribuirle un corte exacto.
