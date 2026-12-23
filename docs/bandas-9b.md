# Bandas y sintonización de señales

En **Fourier → Bandas 9B… → Señales · Sintonización**, la gráfica superior
muestra la entrada y dos salidas. Abajo aparecen |X|/N y las dos ganancias.
Pulsa una muestra o un índice de la DFT para leer sus valores. El botón
de sintonización restablece el centro teórico y σ = 0,5.

<a id="s74"></a>
## 7.4 · Separar tres tonos

Para que una señal real siga siendo real, aplicamos la misma ganancia a
cada par de frecuencias conjugadas. El [motor](../image_processing/operations/bands.py)
usa la distancia circular d al múltiplo de N más próximo. Para una desviación
σ en intervalos de la DFT y un centro μ, define

```text
G(k) = exp(−d(k)² / (2σ²))
H(k) = min(1, (G(k−μ) + G(k+μ)) / (1 + G(2μ)))
P(k) = X(k) H(k)
```

El denominador fija la ganancia en el centro en uno. El límite evita
amplificar el solapamiento. En continua y en Nyquist las dos gaussianas
pueden coincidir. Con μ entero y sin recorte, trasladar una respuesta en
frecuencia multiplica su inversa por exp(±i2πμn/N). Sumando ambos términos
aparece el factor 2 cos(2πμn/N) antes de normalizar.

Elige **Tres tonos**. La entrada suma senos de amplitud uno a 4, 12 y 24 Hz
con N = 64 y 64 muestras/s. Con μ = 12 y σ = 0,5, la salida de paso recupera
el tono central con RMSE 1,77 × 10⁻¹⁵. Al mover el centro a 14, el RMSE
frente a la misma referencia aumenta a 0,706870.

<a id="s741"></a>
## 7.4.1 · Centro fraccionario

La frecuencia angular de sen(10t) es 10 rad/s. Con Ts = 0,05 s y N = 64
se obtiene μ = 10 Ts N / (2π) = 5,092958… La interfaz muestra seis
decimales y usa el valor teórico completo al restablecerlo. Se interpreta
σ = 0,5 como desviación estándar del filtro. En el ruido, 0,3 es la
**varianza** indicada en el enunciado. El [generador](../image_processing/lab/band_signals.py)
usa Box–Muller con semilla local 741. Cambiar el ancho o el centro conserva
exactamente la misma realización.

| Ajuste del seno con ruido | RMSE respecto al seno limpio |
| --- | ---: |
| Entrada | 0,516309 |
| μ teórico, σ = 0,5 | 0,153538 |
| μ teórico, σ = 2 | 0,179228 |
| μ + 2, σ = 0,5 | 0,703647 |

Una banda demasiado ancha deja pasar más ruido. Desplazar una banda
estrecha puede quitar el propio tono. La señal no completa un número
entero de periodos en la ventana.

<a id="s77"></a>
## 7.7 · De frecuencia física a índice

La muestra n se toma en t = n/fs. Igualar 2πfn/fs con 2πkn/N da
k = Nf/fs. El cálculo mantiene fracciones y signo hasta Nyquist. Para
una imagen de alto H y ancho W, u = W fx y v = H fy. En el ejemplo de
20 × 30, (0,25, −0,125) ciclos/píxel da (7,5, −2,5). En una dimensión
par, +N/2 y −N/2 representan la misma posición periódica.

<a id="s771"></a>
## 7.7.1 · Recuperar 100 Hz

En **Recuperar 100 Hz**, sen(200πt) tiene frecuencia 100 Hz. Fija N = 128
y alterna las tasas de muestreo. Se utiliza ruido de varianza 0,3 con
semilla 771 y σ = 0,5 en la DFT. La entrada tiene RMSE 0,541791. Con
800 Hz, el máximo positivo de la salida queda en k = 16 y el RMSE baja
a 0,035844. Con 1600 Hz queda en k = 8 y el RMSE es 0,076046. El mismo
ancho en índices abarca el doble de Hz al duplicar la tasa.

<a id="s78"></a>
## 7.8 · Eliminar la interferencia

La linealidad de la inversa da R = F⁻¹{(1−H)X} = x−p. En las señales 1D
se calculan las dos inversas por separado para contrastar la identidad.
En **Tres tonos**, verifica la ganancia de rechazo 1, 0 y 1 para 4, 12 y
24 Hz respectivamente, con tolerancia 10⁻¹². El máximo de |x−p−r| fue
4,44 × 10⁻¹⁶. En [imágenes](laboratorio-9b.md) se usa la resta antes de
cuantizar y se compara con un patrón de dos orientaciones.

## Reproducir las mediciones

Desde la raíz, con el entorno activo, ejecuta las [pruebas numéricas](../tests/test_bands.py)
y las [pruebas del visor](../tests/test_band_signals.py).

```sh
python -B -m unittest discover -s tests -p 'test_band*.py' -v
```

Para imprimir el centro, los errores antes y después del filtro y el
error máximo de recomposición, usa

```python
from image_processing.lab.band_signals import example, study

for case, rate in (("mix", 64), ("gaussian", 20), ("tuning", 800), ("tuning", 1600)):
    signal = example(case, rate)
    for offset, sigma in ((0, .5), (2, .5), (0, 2)):
        center = signal.target + offset
        print(case, rate, center, sigma, *study(signal, center, sigma)[2:])
```
