# Pares de Fourier · práctica 8B

<a id="s54"></a>

## 5.4 · De la señal a la predicción

Trabajamos con un registro de `N = 128` muestras complejas en doble precisión.
La directa es `X[k] = Σ x[n] exp(−jωkn)`, con `ω = 2π/N` y `n,k = 0,…,127`.
La inversa divide por N. Los índices se interpretan módulo N, así que
`δ[k+5]` vale uno en 123. La primera posición es la continua, k = 0.
Para comparar con gráficas normalizadas por N se divide cada coeficiente
por 128, conservando su fase.

Una caja de L unos desde a aporta una suma geométrica de razón
`r = exp(−jωk)`. Al multiplicar por `1−r` se cancelan los términos interiores.
Así obtenemos `R(k,a,L) = exp(−jωka) (1−rᴸ)/(1−r)` cuando r ≠ 1.
Para k = 0 se suman L unos directamente. La misma expresión sirve para
una frecuencia fraccionaria si se respetan los índices reales del intervalo.

Abre **Fourier → Explorar 8B… → Pares analíticos**. Selecciona la señal
y compara la entrada, la magnitud y la fase. Usa el selector de partes
real e imaginaria para comprobar los signos de los ejemplos.

Desde la raíz del proyecto, con el entorno activado, ejecuta esta comparación.
Para inspeccionar un caso cambia la clave y el índice de las últimas líneas.

```python
from cmath import phase
from image_processing.operations.fourier import transform1d
from image_processing.operations.fourier_pairs import PAIRS, analytic_pair

for key in PAIRS:
    x, predicted = analytic_pair(key)
    observed = transform1d(x)
    error = max(abs(y - p) for y, p in zip(observed, predicted, strict=True))
    print(key, error, sum(abs(y) > 1e-9 for y in observed))

x, predicted = analytic_pair("example3")
k = 32
y = transform1d(x)[k]
print(x[k], predicted[k], y.real, y.imag, abs(y), phase(y) if abs(y) > 1e-9 else None)
```

Compara los valores **antes** de cuantizar. En los 12 pares el mayor error
complejo absoluto observado fue aproximadamente 1,4 × 10⁻¹², inferior a 10⁻⁹.
Usamos este último umbral para contar coeficientes significativos.
La fase se mide en radianes y queda indeterminada donde la magnitud es cero.
Las [pruebas](../tests/test_fourier_pairs.py) comprueban también el soporte
y valores de control independientes de la [predicción](../image_processing/operations/fourier_pairs.py).

<a id="s541"></a>

## 5.4.1 · Exponencial compleja

Multiplicar `exp(jωmn)` por la base de análisis desplaza la razón de
la suma a `exp(−jω(k−m))`. Si m es entero, `R(k−m,0,N)` se anula
salvo en k = m módulo N, donde vale N. Selecciona `exponential` con
m = 5 y comprueba que X[5] = 128, fase 0. Compara con `leakage` al final.

<a id="s542"></a>

## 5.4.2 · Seno

Por Euler, `sin(5ωn) = (exp(j5ωn)−exp(−j5ωn))/(2j)`.
La resta de los picos anteriores da `X[k] = −64j δ[k−5] + 64j δ[k+5]`.
En `sine` inspecciona 5 y 123. Las dos magnitudes valen 64, pero sus
fases son −π/2 y +π/2. El signo depende de la convención de la directa.

<a id="s543"></a>

## 5.4.3 · Coseno

La semisuma de las mismas exponenciales da `cos(5ωn)` y, por linealidad,
`X[k] = 64 δ[k−5] + 64 δ[k+5]`. En `cosine` comprueba ambos valores
reales positivos y fase cero. Cambiar m a 0 o 64 superpondría los picos,
porque m y −m coinciden módulo 128 en continua y Nyquist.

<a id="s544"></a>

## 5.4.4 · Impulso unitario

Al sustituir `δ[n−3]` queda un único término, `X[k] = exp(−j3ωk)`.
Solo su módulo es siempre uno. En `impulse`, X[0] = 1 y X[32] = j.
La fase de `X[k]/X[k−1]` vale −3ω, incluso al cruzar el salto de la fase
principal entre −π y π.

<a id="s545"></a>

## 5.4.5 · Constante

Una constante a multiplica la suma `R(k,0,N)` por a. En `constant`,
las 128 muestras de valor 2 dan X[0] = 256. Comprueba que la magnitud de los otros
127 coeficientes queda por debajo de 10⁻⁹.

<a id="s546"></a>

## 5.4.6 · Escalón unitario

En `step`, la ventana observada deja únicamente los unos de n = 32 a 127.
Son 96 términos y X[0] = 96. Para k ≠ 0 se puede restar el prefijo de
la vuelta completa, `R(k,32,96) = −R(k,0,32)`. El numerador se anula
cuando 32k es múltiplo de 128. Comprueba X[4] ≈ 0 y, en cambio,
X[1] ≈ −20,86774 + 19,86774j.

<a id="s547"></a>

## 5.4.7 · Caja

Para `box` se usan los extremos inclusivos de la suma de las páginas 91–92.
Con d = 10 quedan 21 muestras, de −10 a 10, almacenadas en 118…127 y 0…10.
La desigualdad estricta impresa antes de la suma daría 19.
Al extraer las fases medias del numerador y denominador de `R(k,−10,21)`,
se cancela el desplazamiento y queda `sin(21πk/N)/sin(πk/N)` para k ≠ 0.
Comprueba continua 21, X[32] ≈ −1 y parte imaginaria despreciable.
Como 21 y 128 son coprimos, ningún índice entero entre 1 y 127 cae en un cero.

En `box_zeros`, usa los índices 0…15. La continua es 16 y `16k/128`
es entero en 8, 16, …, 120. Verifica los 15 ceros. Esta vez el centro
es 7,5 y aparece el factor de fase `exp(−jωk·7,5)`.

Para comparar con las figuras 5.3 y 5.4, la integral continua entre −d y d
da `N sin(2πkd/N)/(πk)` con límite 2d en cero. Para d = 10 el área
es 20 y el primer cero positivo está en 6,4. La suma discreta depende
de si se incluyen los extremos y su denominador es periódico en magnitud.

<a id="s548"></a>

## 5.4.8 · Tres ejemplos y fuga espectral

En cada caso observa las componentes real e imaginaria de la señal y de su
DFT, luego compara magnitud y fase. Las predicciones se obtienen sumando
los términos de los apartados anteriores.

1. **`example1`**. Para `cos(ωn) + sin(5ωn)`, la parte real del espectro
   vale 64 en 1 y 127. La imaginaria vale −64 en 5 y +64 en 123.
   Los cuatro picos tienen igual magnitud. Seguimos los signos de la
   ecuación de la página 94, que el comentario bajo la figura 5.5 invierte.
2. **`example2`**. Los dos impulsos `δ[n] + δ[n−3]` dan
   `1 + exp(−j3ωk)`. En 0 se suman y en 64 se cancelan. En 32 se obtiene
   1+j, de magnitud √2 y fase π/4. El impulso en el origen aporta el mismo
   valor real en todos los índices.
3. **`example3`**. Para `1 + δ[n+5] + cos(3ωn) + exp(−jωn)` se obtiene
   `128δ[k] + exp(j5ωk) + 64(δ[k−3]+δ[k+3]) + 128δ[k+1]`.
   Se sigue la señal de la página 92. El impulso en −5 se almacena en 123
   y aporta fase **positiva**, lo que aclara la discrepancia con el desarrollo
   posterior. Comprueba x[32] ≈ 1−j, X[0] ≈ 129 y X[32] ≈ j, de fase π/2.
   En 3, 125 y 127 también se suma el aporte complejo del impulso.

**`leakage`**. Cambia los cinco ciclos de la exponencial por 5,5 dentro
del mismo registro. Al repetir el bloque, la muestra inicial 1 sustituye
a la continuación esperada −1. Ahora `R(k−11/2,0,128)` tiene numerador 2 en toda
la rejilla. La magnitud es
`1/abs(sin(π(k−11/2)/128))`. Comprueba los dos máximos de aproximadamente
81,4894 en 5 y 6 y las 128 magnitudes significativas frente a una sola
con cinco ciclos. La ventana finita reparte el tono entre frecuencias
de análisis porque su frecuencia cae entre dos índices de la DFT.
