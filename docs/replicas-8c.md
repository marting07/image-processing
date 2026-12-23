# Muestreo continuo y réplicas espectrales · 8C

Desde la raíz, con el entorno activo, ejecutar los controles sintéticos del
[motor](../image_processing/operations/replicas.py) y sus
[pruebas](../tests/test_replicas.py).

```sh
python -B -m unittest discover -s tests -p test_replicas.py -v
```

Usamos segundos y Hz, con $X(f)=\int x(t)e^{-j2\pi ft}\,dt$ sobre toda
la recta y signo positivo en la inversa. Si $x$ se mide en V, $X$ se mide
en V·s. Los cálculos usan escalares de doble precisión sin cuantización.
Comparamos valores binarios exactos por igualdad y admitimos un error
absoluto de $10^{-9}$ en las sumas complejas y trigonométricas.

<a id="s510"></a>
## 5.10 · Separación de bandas

Sea $X(f)=\max(0,1-|f|/B)$ con $B=8$ Hz. El triángulo permite fijar un
borde exacto, mientras que la gaussiana ilustrativa de los apuntes tiene
colas infinitas. Al muestrear cada $T$ segundos aparecen copias con centros
$k f_s$, donde $f_s=1/T$, como se deduce en [5.10.3](#s5103).
La banda central termina en $B$ y la siguiente empieza en $f_s-B$.
El espacio libre es $f_s-2B$ cuando esta diferencia es positiva.
Con $f_s>2B$, un filtro ideal que conserve la banda central con ganancia
$T$ y anule las otras copias recupera $X$ y, por inversión, $x$.

En `test_separation_and_touch`, a 24 Hz quedan 8 Hz libres entre 8 y
16 Hz. A 16 Hz los extremos coinciden en 8 Hz, donde ambos triángulos
valen cero. En los dos casos se recuperan exactamente las 65 ordenadas
centrales al dividir por $f_s$. La igualdad es delicada para líneas en
el borde. En `test_nyquist_sine`, $\sin(2\pi\,8t)$ vale cero en todos
los instantes $n/16$ y alcanza uno en $1/32$ s. Las muestras también
serían compatibles con una señal nula.

<a id="s5101"></a>
## 5.10.1 · De la serie a las líneas

Para un periodo $T_0$ escribimos $x(t)=\sum_k c_k e^{j2\pi kt/T_0}$.
Multiplicar por $e^{-j2\pi nt/T_0}$ e integrar durante un periodo da
$T_0 c_n$. Los demás términos integran cero porque completan un número
entero de vueltas. Por tanto,

$$
c_n=\frac{1}{T_0}\int_0^{T_0} x(t)e^{-j2\pi nt/T_0}\,dt,
\qquad X(f)=\sum_k c_k\,\delta(f-k/T_0).
$$

La segunda igualdad se comprueba invirtiendo cada impulso en el sentido
de distribuciones. El peso complejo $c_k$ representa el área de la línea
en V. La delta tiene unidades de Hz⁻¹. Usando $\omega=2\pi f$ en rad/s,
el cambio de variable da $2\pi c_k\delta(\omega-2\pi k/T_0)$ por línea.

Para $3+2\sin(2\pi\,4t)$, `periodic_lines(0.25, {1: -1j, -1: 1j, 0: 3})`
produce posiciones −4, 0 y 4 Hz con pesos $j,3,-j$. En
`test_periodic_lines` la síntesis de estas líneas en $t=n/64$ s,
de $n=0$ a 16, dio un error máximo de $4.44\times10^{-16}$.

<a id="s5102"></a>
## 5.10.2 · Peine continuo y DFT finita

En $p(t)=\sum_n\delta(t-nT)$, el intervalo $[-T/2,T/2)$ contiene un
solo impulso de área unidad. Evaluar la exponencial en cero deja
$c_k=1/T$ para todo entero $k$. Por [5.10.1](#s5101),

$$
P(f)=\frac{1}{T}\sum_k\delta(f-k/T).
$$

`comb_lines(1/8, 2)` muestra cinco líneas del peine infinito en −16, −8,
0, 8 y 16 Hz, todas de peso 8 s⁻¹. El orden limita las líneas presentadas.
La separación angular equivalente es $16\pi$ rad/s.

En `test_comb_and_finite_dft` construimos por separado el vector discreto
`(1,0,0,0,1,0,0,0)` con reloj de 32 Hz. Sus ocho índices de DFT están
separados por 4 Hz y la directa sin normalizar suma $1+e^{-j\pi k}$.
Los índices pares dan 2 y los impares tienen magnitud inferior a
$10^{-9}$. La amplitud 2 cuenta los dos impulsos discretos del registro.
El peso 8 del peine continuo proviene del periodo recíproco.

<a id="s5103"></a>
## 5.10.3 · Muestreo y solapamiento

El producto $x(t)p(t)=\sum_n x(nT)\delta(t-nT)$ transforma en una
convolución. Cada impulso de $P$ traslada $X$ y aporta su peso.

$$
X_p(f)=f_s\sum_{k\in\mathbb Z}X(f-kf_s).
$$

También se obtiene al dividir la integral inversa de $x(nT)$ en intervalos
de anchura $f_s$ y trasladarlos a $[-f_s/2,f_s/2)$. El factor de cada
traslado es $e^{j2\pi kn}=1$. Con $\theta=2\pi fT$ en radianes por
muestra, $df=f_s\,d\theta/(2\pi)$, de modo que la transformada de la
secuencia es $X_p(\theta f_s/(2\pi))$, periódica cada $2\pi$.

En `replicas`, `base` guarda $X$, `sampled` guarda $X_p$ y `overlap`
mide $\max(0,2B-f_s)$ en Hz. Para cada $f$, el centro más cercano
dista $d=\min_k|f-kf_s|$ y el siguiente al otro lado dista $f_s-d$.
A cada lado las distancias crecen en pasos de $f_s$. Las alturas positivas
forman una progresión aritmética, cuya suma es el número de términos por
el promedio del primero y el último. Así se cuentan incluso los centros
fuera de la gráfica. `test_many_copies` contrasta la suma con 41 traslaciones
explícitas a 2.5 Hz.

```python
from image_processing.operations.replicas import replicas

grid = tuple(i / 4 for i in range(-144, 145))
for fs in (24, 16, 12):
    result = replicas(grid, 8, fs)
    error = 0.0
    for i, f in enumerate(grid):
        if abs(f) <= 8:
            error = max(error, abs(result.sampled[i] / fs - result.base[i]))
    print(fs, result.overlap, result.sampled[144 + 2 * fs], error)
```

Resultados de `test_overlap` en 289 posiciones de −36 a 36 Hz.

| $f_s$ (Hz) | $T$ (s) | Solape (Hz) | $X_p(f_s/2)$ | Error máximo en banda tras dividir por $f_s$ |
| ---: | ---: | ---: | ---: | ---: |
| 24 | 1/24 | 0 | 0 | 0 |
| 16 | 1/16 | 0 | 0 | 0 |
| 12 | 1/12 | 4 | 6 | 0.5 |

A 12 Hz se mezclan las bandas entre 4 y 8 Hz y en su reflejo negativo.
En 6 Hz cada copia aporta 0.25 antes de escalar. El resultado es
$12(0.25+0.25)=6$. Dividir por 12 deja 0.5 y la base valía 0.25.
El error máximo ocurre en los bordes de la banda original.
