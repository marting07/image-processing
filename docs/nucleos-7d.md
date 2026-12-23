# 7D · Del núcleo continuo a las muestras de Calderón 4.6

Los [núcleos](../image_processing/operations/spatial_kernels.py) se leen de
izquierda a derecha con índices $k=-r,\ldots,r$. La convolución calcula
$y[n]=\sum_k h[k] f[n-k]$. El paso es un píxel. Los casos siguientes usan
el interior de la señal, con soporte completo, y escalares de doble precisión
sin redondear a intensidades. Al usar la [convolución completa de 7C](../image_processing/operations/sequence_filter.py)
hay que leer la posición almacenada $n+r$ para este origen central.

## Suavizadores · 4.6.1

`smooth_kernel(kind, radius, sigma=1.0)` admite radio entero de 1 a 8 y
$0.6\leq\sigma\leq3$. Solo la gaussiana cambia con σ, la desviación típica
en píxeles. Su varianza es $\sigma^2$. Fijar el radio por separado permite
estudiar el truncamiento. Una campana muy ancha respecto al radio puede
parecer casi uniforme.

| Familia | Construcción | Pesos para radio 1 y σ = 1 |
| --- | --- | --- |
| `box` | Unos divididos entre $2r+1$ | $(1,1,1)/3$ |
| `binomial` | Convolucionar el impulso $2r$ veces con $(1,1)$ y dividir entre $2^{2r}$ | $(1,2,1)/4$ |
| `gaussian` | Muestrear $g(k)=e^{-k^2/(2\sigma^2)}/(\sigma\sqrt{2\pi})$ y dividir entre la suma del soporte | $(0.274069,0.451863,0.274069)$ |

Cada pasada conserva una constante porque la suma de pesos vale 1 y conserva
la rampa porque los pesos son pares. En dos dimensiones, sustituir la suma
horizontal en la vertical da $\sum_j\sum_i h[j]h[i]f[y-j,x-i]$. Esto explica
la separabilidad y la necesidad de conservar la precisión entre pasadas.

## Diferencias y derivadas · 4.6.2

`repeated_difference(n)` parte del impulso y aplica $f[t]-f[t-1]$ hasta
seis veces. Aquí el origen está **en el primer peso**. Expandir
$(1-z)^n$ da la fila de Pascal con signos alternos. La cuarta fila termina
en **+1** para que $(1,-4,6,-4,1)$ anule constantes. El signo final impreso
en la familia de la página 64 contradice esa recurrencia.

Para evaluar en el centro, `difference_kernel(1)` promedia las diferencias
a ambos lados. Los coeficientes $(1/2,0,-1/2)$ producen
$(f[t+1]-f[t-1])/2$. Restar las diferencias de ambos lados da
`difference_kernel(2)` con $(1,-2,1)$. Dos aplicaciones de la primera
centrada tendrían soporte de cinco muestras.

### Hermite y muestreo

Con $z=x/\sigma$ y $d/dx=\sigma^{-1}d/dz$, derivar el producto de un
polinomio y $e^{-z^2/2}$ da

$$
g^{(n)}(x)=(-1/\sigma)^n He_n(z)g(x),\qquad
He_{n+1}=zHe_n-He'_n.
$$

Partiendo de $He_0=1$ y $He_1=z$, la identidad $He'_n=nHe_{n-1}$ se
comprueba por inducción al derivar la última igualdad. Así `hermite(n, z)`
usa $He_{n+1}=zHe_n-nHe_{n-1}$ y `gaussian_samples(n, r, sigma)` devuelve
las muestras analíticas de orden 0 a 6. Por ejemplo,
$g'=-xg/\sigma^2$ y $g''=(x^2-\sigma^2)g/\sigma^4$.
Muestrear la derivada continua y diferenciar una gaussiana discreta
pueden dar pesos distintos.

### Corrección del soporte finito

`gaussian_derivative(n, r, sigma)` devuelve el suavizador normalizado $G$
para orden cero. Para primero y segundo ajusta los momentos
$M_p=\sum_k(-k)^p h[k]$. Al expandir la convolución de $1,x,x^2$ se
obtienen $M_0$, $xM_0+M_1$ y $x^2M_0+2xM_1+M_2$.

- La primera derivada es impar. Dividir entre $M_1$ da pendiente 1.
- A la segunda derivada muestreada $d$ se le resta $(\sum_k d[k])G$.
  Se anula la continua y se conserva la simetría. El resultado es proporcional
  a $(k^2-\sum_j j^2G[j])G[k]$. Su segundo momento es proporcional a la
  varianza de $k^2$ bajo $G$, positiva porque hay masa en 0 y 1. Multiplicar
  por $2/M_2$ da curvatura 2 incluso con radio 1 y σ = 1.
- Los órdenes 3 a 6 conservan las muestras analíticas para inspección.
  No se garantiza que anulen constantes tras truncar.

## Comprobación reproducible

Desde la raíz, ejecutar las [pruebas sintéticas](../tests/test_spatial_kernels.py).

```sh
python -B -m unittest discover -s tests -p test_spatial_kernels.py -v
```

Con radio 1 y σ = 1 se obtuvo $g''[k]=(0,-0.39894228,0)$ antes del
ajuste y $(1,-2,1)$ después, con error menor que $10^{-12}$. Para el
escalón $(0,0,0,10,10,10)$ las diferencias centradas dieron $(0,5,5,0)$
y $(0,10,-10,0)$ en los cuatro centros interiores. En $x=3$ las derivadas
gaussianas primera y segunda sobre $1,x,x^2$ dieron $(0,1,6)$ y $(0,0,2)$
con tolerancia absoluta $10^{-9}$ para los ocho radios y σ en
0.6, 1, 1.5, 2 y 3. La recurrencia en $z=2$ dio
$(1,2,3,2,-5,-18,-11)$ desde orden cero hasta seis.
