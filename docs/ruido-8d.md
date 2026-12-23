# 8D · Filtrado de una sinusoidal

<a id="s623"></a>
## 6.2.3 · ¿Qué se pierde al quitar el 75 % de las frecuencias altas?

En el [experimento](../image_processing/operations/dct_noise.py) generamos
64 muestras de s[n] = sen(0.5n), desde n = 0 hasta 63. Interpretamos
N(0, 0.3) de los apuntes con media cero y **desviación estándar** 0.3.
Para fijar una realización reproducible, un generador local
`Random(623)` entrega dos valores U, V en [0, 1) por muestra.
Usamos la primera componente de Box–Muller.

```text
x[n] = s[n] + 0.3 √(−2 ln(1−U)) cos(2πV)
X    = DCT-II(x)
Y[k] = X[k] si 0 ≤ k < K, y 0 en el resto
y    = DCT-III(Y)
```

Con K = 16 conservamos desde la continua hasta k = 15 y anulamos las
48 posiciones restantes, independientemente de su magnitud. Todas las
operaciones emplean la [convención ortonormal](bases-8d.md#s622) en
doble precisión. Medimos cada salida v contra la señal limpia mediante
RMSE(v) = √(Σ(v[n]−s[n])²/64), sin cuantizar.

### Frecuencia nominal y pico observado

El ejemplo impreso usa el ángulo π(k+1/2)n/64. Igualar su pendiente a
0.5 radianes por muestra da k = 32/π − 1/2 ≈ 9.6859. En la DCT-II el
ángulo es πk(n+1/2)/64. La pendiente ahora da k = 32/π ≈ 10.1859.
El desplazamiento de media muestra cambia de índice.

La proyección depende también de la fase. En k = 10 la base es un
coseno de fase inicial 10π/128, mientras que sen(0.5n) equivale a un
coseno de fase inicial −π/2. Además, la frecuencia nominal queda entre
dos índices. Por eso redondear 10.1859 no predice el máximo. Los
coeficientes limpios para k = 9, 10 y 11 valen aproximadamente 3.092371,
0.236611 y −4.062731. Con ruido valen 3.093590, −0.404985 y −4.112479.
En ambos casos el mayor valor absoluto aparece en **k = 11**.
Como control, un tono cos(πk(n+1/2)/64) con k entero entre 1 y 63
concentra su proyección en k con amplitud √32 por ortogonalidad.

### Reproducción y resultados

Ejecutar desde la raíz del proyecto con el entorno activo.

```sh
python -B - <<'PY'
from image_processing.operations.dct import dct
from image_processing.operations.dct_noise import denoise

r = denoise()
for spectrum in (dct(r.clean), r.spectrum):
    print(spectrum[9:12], max(range(64), key=lambda k: abs(spectrum[k])))
for keep in (0, 8, 11, 12, 16, 32, 64):
    r = denoise(keep)
    print(keep, r.before, r.after)
PY
python -B -m unittest discover -s tests -p 'test_dct_noise.py' -v
```

| K | Fracción conservada | RMSE antes | RMSE después |
| ---: | ---: | ---: | ---: |
| 0 | 0 % | 0.322951 | 0.700747 |
| 8 | 12.5 % | 0.322951 | 0.670393 |
| 11 | 17.1875 % | 0.322951 | 0.552780 |
| 12 | 18.75 % | 0.322951 | 0.218406 |
| 16 | 25 % | 0.322951 | 0.158584 |
| 32 | 50 % | 0.322951 | 0.230180 |
| 64 | 100 % | 0.322951 | 0.322951 |

Al pasar de 11 a 12 coeficientes entra el pico en k = 11. Con 16
coeficientes el error cae a menos de la mitad del inicial para esta
semilla. Con 64 se recupera la señal ruidosa completa. Una semilla
distinta puede cambiar qué corte produce el menor error.

Las [pruebas](../tests/test_dct_noise.py) verifican la máscara, los
extremos, la semilla y los tonos. `test_example_623` contrasta el RMSE
con la energía del error en frecuencia por Parseval y
`test_frequency_grid` comprueba los índices. La tolerancia absoluta
de los controles numéricos es 10⁻⁹.
