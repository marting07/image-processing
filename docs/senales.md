# Etapa 7B · Señales

Desde la raíz del proyecto, con Python 3.13 y el entorno activo, ejecutar
las [pruebas](../tests/test_signals.py) del [motor](../image_processing/operations/signals.py).

```sh
python -B -m unittest tests.test_signals -v
```

Para repetir un solo experimento, añadir el nombre de la clase y el método,
por ejemplo `python -B -m unittest tests.test_signals.SignalTests.test_discrete_examples -v`.
Los ejemplos usan reales de doble precisión, sin recorte ni redondeo a bytes.
Los valores trigonométricos admiten error absoluto de 10⁻¹². Las fracciones,
conteos y sumas de múltiplos pequeños de 1/4 se comparan exactamente.
`test_invalid_inputs` comprueba el rechazo de pasos inválidos, ventanas sin
centro y entradas aproximadas al calcular periodos discretos.

<a id="s21"></a>
## 2.1 Definiciones

La amplitud de una señal es una magnitud medida, por ejemplo en voltios.
El argumento continuo t recorre los reales en segundos. El índice discreto
n es entero y carece de unidad. Con un paso Δt positivo, la muestra
x[n] = x(nΔt) conserva la unidad de amplitud y la frecuencia de muestreo
es 1/Δt. En una fila de imagen se puede sustituir tiempo por posición,
segundos por píxeles y voltios por niveles de gris.

En `test_sampling_units`, ejecutar `sample(lambda t: 4 * t, range(-2, 3), 0.25)`.
La pendiente de 4 V/s multiplicada por 0.25 s produce incrementos de 1 V.
La ventana de cinco muestras a 4 Hz devuelve (−2, −1, 0, 1, 2) V.
Su primer elemento corresponde a n = −2. El motor solo evalúa los índices
pedidos y no prolonga la ventana por los bordes.

<a id="s22"></a>
## 2.2 Señales básicas de tiempo continuo

En `test_common_axis`, evaluar cada función en los mismos instantes con
`sample(signal, range(-1, 2), 0.25)`. Leer la tabla por columnas para comparar
amplitudes y por filas para seguir cada señal.

| Función de t | −0.25 s | 0 s | 0.25 s |
| --- | ---: | ---: | ---: |
| cos(2πt) | 0 | 1 | 0 |
| exp(j2πt) | −j | 1 | j |
| Rectángulo de ancho 0.5 s y área 1 | 2 | 2 | 0 |
| Escalón | 0 | 1 | 1 |

Las funciones se definen también entre estos instantes. Por ejemplo,
cos(2π/8) = √2/2 queda entre la segunda y la tercera muestras. El rectángulo
es una aproximación del impulso continuo que permite comparar áreas.

<a id="s221"></a>
## 2.2.1 Señal sinusoidal

`sinusoid(t, A, f, φ)` evalúa A cos(2πft + φ), con f en Hz, ω = 2πf en rad/s
y φ en radianes. Para A y f distintos de cero, la amplitud es |A| y el
menor avance de fase de una vuelta da T = 1/|f|. Para obtener un seno
se resta π/2 a su fase al llamar al coseno.

En `test_phase_and_amplitude`, fijar A = 3, f = 2 y φ = −π/2.
En t = 1/8 s el ángulo es 0 y la salida vale 3. En t = 3/8 s el ángulo
es π y la salida vale −3. El máximo vuelve a aparecer en 5/8 s, medio
segundo después del primero.

<a id="s222"></a>
## 2.2.2 Exponencial compleja

Por Euler, exp(jωt) = cos(ωt) + j sen(ωt), con j² = −1. El módulo al
cuadrado es cos²(ωt) + sen²(ωt) = 1. Un factor complejo C multiplica
el módulo por |C|. Un exponente con parte real a introduce además el
factor exp(at). El motor usa C = 1 y a = 0.

En `test_euler`, elegir f = 1/(2π) Hz para tener ω = 1 rad/s.
`exponential(t, 1 / tau)` en 0, π/2, π y −π/2 s devuelve 1, j, −1 y −j.
Se comprueban por separado parte real, imaginaria y módulo.

<a id="s223"></a>
## 2.2.3 Impulso unitario

La delta de Dirac se define por su acción bajo la integral.
Al integrar g(t) δ(t − a) en toda la recta se obtiene g(a) para una
función de prueba suave. De ahí que el tren de muestreo ponderado sea
Σ x(nΔt) δ(t − nΔt). Los números x[n] son los pesos de los impulsos.
Asignar 1 a un solo punto y 0 al resto daría integral cero en tiempo continuo.

`pulse(t, w)` toma altura 1/w en [−w/2, w/2) y cero fuera. Su área es
w/w = 1 y al reducir w promedia g en intervalos cada vez más próximos
al origen. `test_unit_mass` prueba w = 1, 1/2 y 1/4 s con paso w/8.
El extremo derecho abierto deja ocho contribuciones de (1/w)(w/8).
En cambio, la delta de Kronecker `delta(n - 2)` para n = 0…4 da
(0, 0, 1, 0, 0). Aquí la suma directa vale 1.

<a id="s224"></a>
## 2.2.4 Escalón unitario

`step(t)` vale 0 para t negativo y 1 desde el origen, incluido.
En continuo su derivada en el sentido de distribuciones es la delta
de Dirac. Integrar el impulso incluyendo la masa del extremo superior
da la convención elegida en cero.

En `test_step_difference`, evaluar u(n − 3) en 2, 3 y 4 para obtener
(0, 1, 1). Al restar u[n] − u[n − 1] ambos términos son iguales salvo
en n = 0, donde queda 1 − 0. Se comprueba la igualdad con δ[n] de −5 a 5.

<a id="s23"></a>
## 2.3 Señales periódicas

Un periodo positivo debe conservar la señal en **todo** su dominio. En
tiempo discreto debe ser entero. El fundamental es el menor periodo
positivo, si existe. Una ventana finita permite refutar candidatos y
comprobar predicciones. La justificación general proviene de la fórmula.

En `test_period_and_counterexample`, desplazar exp(−j4πt) en T segundos
multiplica por exp(−j4πT). Exigir que valga 1 da 2T entero y mínimo
T = 1/2 s. Con T = 1/4 s cambia de signo. Para f = 0 cualquier T positivo
sirve y en continuo no hay mínimo. El escalón es aperiódico, pues para
cada T positivo se cumple u(−T) = 0 y u(0) = 1. La prueba ensaya diez
desplazamientos enteros en este último caso.

<a id="s231"></a>
## 2.3.1 Periodos de combinaciones

Si T₁/T₂ = m/n en términos mínimos, nT₁ = mT₂ es el menor periodo común.
Para tonos distintos presentes en la suma, al trasladar cada exponencial
su coeficiente se multiplica por exp(jωT). Como las exponenciales de
frecuencias distintas son linealmente independientes, cada factor debe
valer 1. Antes de aplicar la regla hay que agrupar términos iguales y
eliminar cancelaciones. Con frecuencias angulares enteras positivas,
`harmonic_period` calcula 2π dividido por su máximo común divisor mediante
el algoritmo de Euclides.

Repetir `test_continuous_examples`. Se compara cada valor en tres instantes
con el de un periodo después y se refuta medio periodo en t = 1/32 s.

| Señal | Cuenta | T en s |
| --- | --- | ---: |
| cos(25πt) | 2π/(25π) | 2/25 |
| sen(5t) + cos(6t) | Cinco vueltas del primer tono y seis del segundo | 2π |
| sen(20t) − sen(4t) | Cinco vueltas del primero y una del segundo | π/2 |
| sen²(2πt) | (1 − cos(4πt))/2 tiene un único tono variable de 2 Hz | 1/2 |

Para cos(2πt) + cos(2π√2 t), el máximo 2 en cero solo se repetiría
si tanto T como √2 T fueran enteros. Su cociente sería racional, en
contradicción con la irracionalidad de √2. La prueba verifica que los
primeros diez enteros positivos tampoco alcanzan el máximo.

<a id="s232"></a>
## 2.3.2 Periodo después del muestreo

Para cos(0.2πt), f = 1/10 Hz y el periodo continuo es 10 s.
Si fΔt = p/q en términos mínimos, volver al máximo inicial exige
N p/q entero. El menor N positivo es q y desplazar q índices añade
p vueltas completas a cualquier muestra. Para un producto irracional
no existe ese entero. `discrete_period` recibe fracciones exactas para
evitar confundir el redondeo binario con la razón deseada.

En `test_discrete_examples`, calcular
`discrete_period(Fraction(1, 10), Fraction(k, 10))` para k = 1, 2 y 3.
Comparar dos bloques completos de N muestras y descartar todos los
desplazamientos menores comprobando que el primer valor no se repite.

| Δt en s | Ciclos por muestra | N en muestras | NΔt en s |
| ---: | ---: | ---: | ---: |
| 1/10 | 1/100 | 100 | 10 |
| 2/10 | 1/50 | 50 | 10 |
| 3/10 | 3/100 | 100 | 30 |

**Corrección al ejemplo de la página 36.** Con Δt = 3/10 s, el cociente
100/3 expresa cuántos pasos caben en una sola vuelta. Tras tres vueltas
sí se llega a un índice entero. La secuencia es periódica.

<a id="s24"></a>
## 2.4 Señales pares e impares

En una ventana de −M a M, invertir la tupla intercambia n con −n.
La suma P[n] = (x[n] + x[−n])/2 queda igual al reflejar y la diferencia
I[n] = (x[n] − x[−n])/2 cambia de signo. Al sumar P + I se cancelan
los términos reflejados y se recupera x.

En `test_parity_reconstruction`, llamar a `parity((1, 2, 3, 6, 8))`.
Se obtiene P = (4.5, 4, 3, 4, 4.5) e I = (−3.5, −2, 0, 2, 3.5).
En el extremo izquierdo 4.5 − 3.5 = 1. La prueba recupera los cinco
valores y comprueba también la ventana de una sola muestra.

<a id="s241"></a>
## 2.4.1 Cancelación, producto y energía

Reutilizar las dos partes anteriores en `test_odd_product_and_energy`.

1. I[0] = −I[0] implica I[0] = 0. En una ventana simétrica se cancelan
   las parejas de índices opuestos. Aquí −3.5 − 2 + 0 + 2 + 3.5 = 0.
   En una suma bilateral infinita se necesita convergencia para sumar
   ambas colas por separado. Por ejemplo, x[n] = n solo se cancela
   al truncar simétricamente.
2. P[−n] I[−n] = −P[n] I[n]. El producto (−15.75, −8, 0, 8, 15.75)
   también es impar y suma cero.
3. Para muestras reales, al sumar (P + I)² desaparece el término cruzado
   2Σ PI. La energía de la entrada es 1 + 4 + 9 + 36 + 64 = 114.
   Las partes aportan 81.5 y 32.5, cuya suma es 114. Para extender la
   igualdad a toda la recta discreta basta suponer energía finita.
