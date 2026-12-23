# Derivadas espaciales · Etapa 7D

Los apartados 4.6–4.6.2 de Calderón permiten seguir una misma señal desde
el promedio local hasta el cambio de intensidad y la curvatura. En esta
práctica cada resultado conserva el signo y las fracciones. Para construir
los pesos, consulta [Núcleos 1D](nucleos-7d.md).

## De una suma a dos pasadas

El [motor](../image_processing/operations/spatial_derivatives.py) recibe un
plano gris `uint8` con entre 1 y 512 muestras por eje. En `I[y,x]`, la
columna aumenta hacia la derecha y la fila hacia abajo. Cada píxel representa
un paso de longitud uno. Los índices de cada núcleo comienzan en −r y
terminan en r. La convolución usa el desplazamiento con signo menos.

$$
T(a,b)I[y,x] = \sum_j b[j]\sum_i a[i] I[y-j,x-i].
$$

La suma interior se calcula una vez por posición y se guarda en doble
precisión. La segunda pasada lee columnas de ese plano. Al distribuir
el producto se recupera la suma directa con matriz de pesos
$K[j,i]=b[j]a[i]$. Para un soporte de lado 7 se pasa de 49 a 14 productos
por píxel interior antes de omitir pesos nulos.

La misma extensión se aplica por eje. `zero` aporta cero sin renormalizar,
`replicate` copia el extremo y `reflect` refleja sin repetirlo. Para la
columna [10, 30, 50], la muestra en −1 vale respectivamente 0, 10 y 30.
La derivada vertical central en la primera fila resulta 15, 10 y 0. Si el
eje tiene longitud uno, la reflexión siempre vuelve a su única muestra.

## Qué se deriva

Sea $g$ el suavizador de caja, binomial o gaussiano de suma unitaria,
con radio de 1 a 8. Para la gaussiana se usa una desviación estándar
$0.6 \leq \sigma \leq 3$ en píxeles. El plano `smooth` es $T(g,g)I$ en
los tres métodos. Cada plano de salida usa `float64`.

- **central** calcula las diferencias sobre $I$. Promediar la diferencia hacia
  atrás de los apuntes con la diferencia hacia delante centra la primera
  derivada en el píxel. Así $D_x f=(f[y,x+1]-f[y,x-1])/2$. Restar ambas
  pendientes da $D_{xx} f=f[y,x+1]-2f[y,x]+f[y,x-1]$. En vertical se
  desplaza la fila. La mixta aplica $D_y$ al resultado de $D_x$.
- **smoothed** aplica esas mismas diferencias a `smooth` sin redondear.
  Las muestras fuera del plano suavizado se extienden de nuevo al derivar.
- **gaussian** requiere el suavizador gaussiano. Usa las derivadas de la
  campana muestreadas y corregidas por momentos, $g_1$ y $g_2$.
  Convoluciona directamente la entrada con cada par de la tabla.

| Plano | Horizontal | Vertical |
| --- | --- | --- |
| `dx` | $g_1$ | $g$ |
| `dy` | $g$ | $g_1$ |
| `dxx` | $g_2$ | $g$ |
| `dxy` | $g_1$ | $g_1$ |
| `dyy` | $g$ | $g_2$ |

En la señal infinita, por asociatividad, derivar por diferencias tras
suavizar equivale a convolucionar con la diferencia del núcleo suavizador.
La derivada de la campana continua muestreada puede dar otros valores
incluso en el interior. La diferencia centrada incorpora muestras a un paso
más allá del radio y aproxima la pendiente con una secante.

El gradiente $(d_x,d_y)$ apunta al mayor aumento de intensidad, perpendicular
al borde local. Su `magnitude` es $\sqrt{d_x^2+d_y^2}$ en niveles por píxel.
El plano `angle` guarda $\operatorname{atan2}(d_y,d_x)\,180/\pi$ entre
−180° y 180°, con 0° a la derecha y +90° hacia abajo. Si la magnitud es
menor o igual a $10^{-10}$, la dirección es indefinida y se guarda `NaN`.

El plano `laplacian` suma `dxx` y `dyy` en niveles por píxel cuadrado. Las
diferencias centrales suman los cuatro vecinos axiales y restan cuatro veces
el centro. En el método gaussiano la linealidad da el Laplaciano de
Gaussiana (LoG) con núcleo $g_2[i]g[j]+g[i]g_2[j]$. Su centro negativo
produce un mínimo ante un impulso claro.

## Experimentos reproducibles

Desde la raíz, con el entorno del proyecto, ejecuta las
[pruebas sintéticas](../tests/test_spatial_derivatives.py).

```sh
python -B -m unittest discover -s tests -p test_spatial_derivatives.py -v
```

1. **Rampa.** En 9 × 9 usa $100+3x+4y$ desde la esquina superior izquierda.
   En (4, 4), con radio 3 y σ = 1, los tres métodos conservan el nivel 128
   en el suavizado. El gradiente (3, 4) mide 5 y apunta a 53.1301°.
   Las segundas derivadas se anulan. Cambia los signos para recorrer
   los cuatro cuadrantes en `test_ramp_and_orientation`.
2. **Escalón.** En [0, 0, 0, 101, 101, 101] con réplica, la diferencia
   central da 50.5 en las columnas 2 y 3. El Laplaciano pasa de +101 a
   −101. Con caja de radio uno y `smoothed`, la pendiente en la columna 2
   vale $(202/3-0)/2=101/3$ antes de cuantizar.
3. **Polinomio.** Toma $100+x^2+2xy+3y^2$ con ambos ejes de −4 a 4.
   En el origen se obtienen `dxx` = 2, `dxy` = 2, `dyy` = 6 y Laplaciano 8.
   Allí el gradiente se anula y el ángulo queda indefinido.
4. **Separabilidad.** En `test_separable_matches_direct` se recorre una
   matriz de 2 × 4 con soporte de 7 × 7 y los tres bordes. Cada suavizador
   y las cinco derivadas gaussianas coinciden con la suma directa en cada
   píxel con tolerancia absoluta de $10^{-9}$.
5. **Ruido impulsivo.** En un plano de 11 × 11 de nivel 100 eleva (5, 5)
   a 180. Usa gaussiana de radio 3, σ = 1 y reflexión. Los valores
   observados en `test_impulse_noise_and_log` se redondean aquí a seis
   decimales. La respuesta junto al impulso se atenúa y el Laplaciano
   suavizado cambia de signo entre el centro y dos píxeles a la derecha.

| Método | dx (4, 5) | Laplaciano (5, 5) | Laplaciano (7, 5) |
| --- | ---: | ---: | ---: |
| central | 40 | −320 | 0 |
| smoothed | 5.507607 | −20.050080 | 3.063398 |
| gaussian | 7.758487 | −26.178574 | 3.571970 |
