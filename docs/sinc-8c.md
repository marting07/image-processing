# Reconstrucción sinc · 8C

El [motor](../image_processing/operations/sinc.py) recibe tiempos en segundos
para generar la señal y posiciones en muestras para interpolar. Se trabaja
con reales de doble precisión, sin recorte ni cuantización. Para repetir las
[pruebas](../tests/test_sinc.py) desde la raíz, ejecutar
`python -B -m unittest tests.test_sinc -v`. Los nodos se comparan por
igualdad exacta y los espectros y RMSE con tolerancia absoluta de 10⁻⁹.

<a id="s5104"></a>
## 5.10.4 · Integración de la señal continua

Sean $T>0$ el intervalo entre muestras y $u=t/T$. Si el espectro de la
señal está contenido estrictamente en $|\Omega|<\pi/T$, las réplicas no
se solapan. En esa banda, multiplicar por $T$ compensa la escala $1/T$
del espectro muestreado. Al sustituir la serie de las muestras en la
inversa de Fourier, el peso del término $x(nT)$ es

$$
\frac{T}{2\pi}\int_{-\pi/T}^{\pi/T}e^{j\Omega(t-nT)}\,d\Omega
=\frac{\sin(\pi(u-n))}{\pi(u-n)}=\operatorname{sinc}(u-n).
$$

En $u=n$ la integral vale uno. En cualquier otro entero vale cero.
La reconstrucción ideal suma sobre todos los enteros. La función
`interpolate` repite un bloque de $N$ valores y limita la suma a un
radio entero $R\geq 1$ sin reajustar los pesos.

$$
\hat x_R(t)=\sum_{n=\lceil u-R\rceil}^{\lfloor u+R\rfloor}
x[n\bmod N]\operatorname{sinc}(u-n).
$$

La extensión supone que el bloque se repite también a la izquierda.
Una discontinuidad en la unión puede alterar la interpolación. En nodos
enteros se lee directamente la muestra para evitar residuos de redondeo.
Entre dos nodos hay $2R$ términos. Por ejemplo, para `(1, 2, 3, 4)` en
$u=-0.5$, el radio 1 aporta $(4+1)2/\pi$. Con radio 2 se añade
$-(3+2)2/(3\pi)$. Incluso una constante de valor uno da $4/\pi$ a mitad
del intervalo con radio 1. La prueba `InterpolationTest` verifica la
extensión, los signos, el truncamiento y la conservación de los nodos.

<a id="s5105"></a>
## 5.10.5 · Ejemplos

### 1 · Razón de Nyquist

Para $1+\cos(2000\pi t)+\sin(4000\pi t)$ las frecuencias positivas son
1000 y 2000 Hz. Hay que superar 4000 Hz, equivalentes a $8000\pi$ rad/s,
para separar las réplicas con margen. A 8000 Hz la DFT de ocho muestras
da $[8,4,-4j,0,0,0,4j,4]$. A 4000 Hz el seno se evalúa en múltiplos
de π y desaparece. La fase importa en el límite.

Para $\sin(200\pi t)/(\pi t)$, integrar $e^{j\Omega t}/(2\pi)$ entre
$-200\pi$ y $200\pi$ recupera la señal. La caja espectral de altura uno
tiene semiancho 100 Hz y su razón de Nyquist es 200 Hz o $400\pi$ rad/s.
El valor en el origen es 200 por continuidad. La prueba
`test_example_1_nyquist` verifica las líneas del primer caso y los ceros
y puntos intermedios de $200\operatorname{sinc}(200t)$ en el segundo.

### 2 · Dos intervalos de muestreo

La identidad $\sin^2(10\pi t)=(1-\cos(20\pi t))/2$ fija el ancho de banda
en 10 Hz. Ambos muestreos superan 20 Hz. En $N=128$ muestras caben
$k=10NT$ ciclos enteros, así que repetir el bloque conserva la señal.
En la [DFT directa](../image_processing/operations/fourier.py) sin escalado,
el término constante aporta $N/2$ y cada exponencial aporta $-N/4$.

| T (s) | Frecuencia de muestreo (Hz) | X[0] | Índices con valor −32 | Error máximo de los 128 coeficientes |
| --- | ---: | ---: | --- | ---: |
| 5/256 | 51.2 | 64 | 25 y 103 | 1.00 × 10⁻¹³ |
| 5/128 | 25.6 | 64 | 50 y 78 | 1.89 × 10⁻¹³ |

`test_example_2_spectra` contrasta todos los coeficientes complejos.
Para medir la interpolación, `test_midpoint_rmse` calcula la raíz de la
media de los errores al cuadrado en $u=n+0.5$ para $n=0,\ldots,127$.
Incluye el intervalo que une el último nodo con el siguiente bloque.

| T (s) | RMSE con radio 4 | RMSE con radio 64 | Error máximo en los nodos |
| --- | ---: | ---: | ---: |
| 5/256 | 0.040277384 | 0.003287560 | 0 |
| 5/128 | 0.070880706 | 0.005776912 | 0 |

Con ambos radios el error aumenta al reducir la frecuencia de muestreo
en este ensayo. El error residual procede de truncar la sinc aun sin
aliasing. Los dos radios ensayados no establecen monotonía general.

### 3 · Reproducción del código impreso

Con $T=5/128$ s, `printed_interpolate` usa los índices fijos desde
$-3N$ hasta $3N-1$, como en la página 125. Para $u=1.5$ son −384 a 383.
El radio centrado de 384 toma también 768 términos, de −382 a 385.
Solo la segunda regla desplaza la ventana junto con el tiempo.

| u | t (s) | Señal analítica | Suma impresa | Radio 384 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.0390625 | 0.886505227 | 0.886505227 | 0.886505227 |
| 1.5 | 0.05859375 | 0.928864305 | 0.928864338 | 0.927394630 |
| 2 | 0.078125 | 0.402454839 | 0.402454839 | 0.402454839 |

La tabla de la página 128 coincide a seis decimales. En $1.5T$ el redondeo
oculta un error de aproximadamente $3.29\times10^{-8}$ de la suma impresa.
`test_example_3_fixed_window` comprueba ambos límites y distingue las dos
sumas en ese punto con tolerancia absoluta de 10⁻¹².

Para repetir los cálculos de los ejemplos 2 y 3, ejecutar desde la raíz

```python
from math import sqrt
from image_processing.operations.fourier import transform1d
from image_processing.operations.sinc import (
    interpolate, printed_interpolate, squared_sine, squared_sine_samples,
)

for T, k in ((5 / 256, 25), (5 / 128, 50)):
    x = squared_sine_samples(T)
    expected = {0: 64, k: -32, 128 - k: -32}
    print(T, max(abs(z - expected.get(i, 0)) for i, z in enumerate(transform1d(x))))
    for radius in (4, 64):
        total = 0.0
        for n in range(128):
            u = n + 0.5
            total += (interpolate(x, u, radius) - squared_sine(u * T)) ** 2
        print(radius, sqrt(total / 128))

T = 5 / 128
x = squared_sine_samples(T)
for u in (1, 1.5, 2):
    print(u, squared_sine(u * T), printed_interpolate(x, u), interpolate(x, u, 384))
```
