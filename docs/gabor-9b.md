# Gabor · Sintonía y orientación

El [motor](../image_processing/operations/gabor.py) devuelve muestras complejas
sin cuantizar. Las [pruebas](../tests/test_gabor.py) se reproducen desde la raíz
con Python 3.13 mediante `python -B -m unittest discover -s tests -p test_gabor.py -v`.
Las entradas son arreglos finitos `uint8`, `float64` o `complex128` y las salidas
son copias independientes en `complex128`.

<a id="s75"></a>
## 7.5 · De un tono a dos componentes

Para una secuencia de longitud N, la frecuencia f = μ/N se mide en ciclos
por muestra. Con σ en [0,5, 6] muestras, el radio es r = ⌈3σ⌉.
Para cada desplazamiento entero de −r a r usamos

```text
w[k] = exp(−k²/(2σ²))
g[k] = w[k] / Σⱼ w[j]
h[k] = g[k] (cos(2πfk) + i sen(2πfk))
z[n] = Σₖ h[k] s[(n−k) mod N]
```

La envolvente discreta suma uno aun después de truncarla. Se normaliza
antes de modular. Para un tono periódico s[n] = exp(i(2πνn + φ)), con νN entero,
s[n−k] = s[n] exp(−i2πνk). Al factorizar s[n] resulta la respuesta
H(ν) = Σₖ g[k] exp(−i2π(ν−f)k) = G(ν−f). En sintonía vale uno y se conserva
la fase. Usar solo la parte real del núcleo promediaría G(ν−f) y G(ν+f).
La respuesta compleja permite distinguir signos, salvo cuando coinciden
módulo uno, como en −0,5 y +0,5. A f = 0 se recupera el suavizado gaussiano.
Fuera de sintonía puede pasar algo de continua porque no se resta la media.

**Cálculo pequeño.** Con σ = 0,5 y f = 1/4 se tiene r = 2.
Si a = exp(−2) y b = exp(−8), los coeficientes de `kernel1d` son
(−b, −ia, 1, ia, −b) / (1 + 2a + 2b). El centro vale 0,786571 y el
vecino derecho 0,106451i. Lo comprueba `test_kernel_quadrature`.

**Medición.** En `test_tone_gain_and_phase`, N = 32, ν = 1/8, φ = 0,37 rad
y σ = 2. La ganancia de `gabor1d` a f = 1/8 fue 1 y el máximo de |z−s|
fue 1,57 × 10⁻¹⁵ o menor. Al ajustar f = −1/8 el módulo bajó a 0,007066771.
La tolerancia absoluta del tono sintonizado es 10⁻¹³.

<a id="s751"></a>
## 7.5.1 · Qué franjas detecta el filtro

La imagen se indexa [y, x], con x hacia la derecha e y hacia abajo.
Para ancho W y alto H, las coordenadas espectrales (k₀, l₀) corresponden a
(fx, fy) = (k₀/W, l₀/H) ciclos por píxel. Cada componente admite de −0,5 a
+0,5. Las franjas de fase constante son perpendiculares a (fx, fy).
Por ejemplo, (1/8, 0) detecta franjas verticales.

Con una misma σ en ambos ejes, la envolvente isotrópica se recorta a un
cuadrado. Al sumar los ángulos de ambas portadoras se obtiene el producto

```text
h[v,u] = g[v] g[u] exp(i2π(fx u + fy v)) = hx[u] hy[v]
       = (a + ib)(c + id) = (ac − bd) + i(ad + bc)
z[y,x] = Σᵥ Σᵤ h[v,u] I[(y−v) mod H, (x−u) mod W]
```

Así, `gabor2d` puede aplicar hx por filas y después hy por columnas manteniendo
la parte imaginaria intermedia. Con L = 2r + 1, son 2L productos complejos
por píxel frente a L² al evaluar la suma doble con `direct=True`. Para σ = 2
son 26 frente a 169. La referencia directa está pensada para casos pequeños.
La extensión periódica repite muestras si el soporte excede un eje y puede
mezclar bordes opuestos de una fotografía.

**Experimento reproducible.** En `test_stripe_orientation` se evalúa
I[y,x] = cos(2π(x−y)/8) en 16 × 16. Las franjas siguen (1,1). Con σ = 2
y la misma frecuencia radial se obtuvieron los siguientes resultados.

| (fx, fy) | Módulo en [0,0] | Máximo de la diferencia absoluta entre métodos |
| --- | ---: | ---: |
| (1/8, −1/8) | 0,500024970 | < 2,5 × 10⁻¹⁶ |
| (1/8, 1/8) | 0,007066771 | < 1 × 10⁻¹⁶ |

El coseno reparte su amplitud por mitades entre dos exponenciales opuestas.
En sintonía, el residuo de la opuesta aporta 0,007066771²/2 en el origen.
Dos columnas después, z[0,2] ≈ 0,499975030i, lo que comprueba el signo de la
fase. El ensayo compara el plano complejo completo con tolerancia absoluta
10⁻¹³. `test_periodic_impulse` calcula directamente la exponencial en torno a
una esquina. `test_direct_matches_separable` incluye planos rectangulares,
una sola fila, una sola columna y 1 × 1 con tolerancia absoluta 10⁻¹².
