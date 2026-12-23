<a id="s76"></a>
# 7.6 · Filtro de Wiener

¿Qué sucede al invertir un filtro que atenúa mucho una frecuencia? Si
la observación es $Y=HX+N$, dividir por $H$ suma el error $N/H$ al
coeficiente original. Con $H=0$ se pierde toda la información sobre ese
coeficiente. El [motor](../image_processing/operations/wiener.py) permite
estudiar ambos casos antes de cuantizar la imagen.

## De la convolución a las ecuaciones 7.41 y 7.42

Usamos convolución circular y la [DFT del laboratorio](fourier.md), con
signo negativo en la directa y divisor igual al número de píxeles en la
inversa. El índice $[v,u]$ indica fila y columna, con continua en $[0,0]$.
Buscamos una imagen que minimice

$$
J(x)=\|y-h*x\|_2^2+\beta\|l*x\|_2^2,\qquad \beta\ge 0.
$$

El segundo término penaliza la energía de la imagen tras aplicar el operador
$l$. Por Parseval, salvo un factor positivo común, cada frecuencia aporta
$|Y-HX|^2+\beta|LX|^2$. Al desarrollar los cuadrados queda

$$
|Y|^2-2\operatorname{Re}(\overline X\,\overline H Y)
+D|X|^2,\qquad D=|H|^2+\beta|L|^2.
$$

Igualar a cero las derivadas respecto de las partes real e imaginaria de
$X$ da $DX=\overline H Y$. La conjugación corresponde al adjunto del filtro,
que para un núcleo real invierte los desplazamientos. Si $D>0$, el mínimo
es único y se obtiene con la ecuación 7.41 de Calderón.

$$
\widehat X=GY,\qquad G=\frac{\overline H}{|H|^2+\beta|L|^2}.
$$

Cuando $|L|$ es constante, $\gamma=\beta|L|^2$ y resulta la ecuación 7.42,
$G=\overline H/(|H|^2+\gamma)$. En `restore_spectrum(Y, H, strength)`,
`strength` es γ. Al proporcionar `penalty=L`, es β. Se usan planos de igual
forma, `complex128` para Y y `float64` o `complex128` para H y L. El método
devuelve la estimación y la ganancia complejas, junto con el conteo de
frecuencias protegidas. Se rechazan valores no finitos y desbordamientos.

Para los filtros normalizados del laboratorio, si $D\le 10^{-12}$ fijamos
$G=\widehat X=0$ y sumamos uno a `blocked`. Con $D=0$ esta elección tiene
norma mínima. En valores positivos diminutos el corte sacrifica información
para limitar la amplificación. Es un umbral absoluto sobre el denominador.
Si $H=0$ y $\gamma=1$, la ganancia también vale cero pero el denominador
es válido y el contador queda intacto.

## Dos píxeles con ruido fijo

El laplaciano positivo resta del cuádruple de cada píxel sus cuatro vecinos
periódicos. Los desplazamientos opuestos aportan un par de exponenciales
conjugadas por eje. Para alto $M$ y ancho $W$, `laplacian_response((M, W))`
calcula

$$
L[v,u]=4-2\cos(2\pi u/W)-2\cos(2\pi v/M).
$$

La continua queda libre de penalización. En una fila de dos píxeles,
$L=[0,4]$. Al filtrar $[12,8]$ con el núcleo $[5/8,3/8]$ obtenemos
$[10.5,9.5]$. Sumamos el ruido $[0.5,-0.5]$ y observamos $[11,9]$.
Su DFT es $Y=[20,2]$ y la del núcleo es $H=[1,1/4]$.

| Método | Ganancia G | Espectro de salida | Imagen | RMSE frente al original |
| --- | --- | --- | --- | --- |
| Observación | [1, 1] | [20, 2] | [11, 9] | 1 |
| Inversión con β = 0 | [1, 4] | [20, 8] | [14, 6] | 2 |
| Laplaciano con β = 1/256 | [1, 2] | [20, 4] | [12, 8] | 0 |

La coincidencia exacta depende del ruido elegido. En la segunda frecuencia,
$D=1/16+16/256=1/8$, así que la ganancia baja de 4 a 2. Con otro ruido
puede aumentar el error. El motor recibe la regularización como parámetro.

## Comprobaciones reproducibles

Desde la raíz, con el entorno del proyecto activo, ejecuta las
[pruebas de Wiener](../tests/test_wiener.py).

```sh
python -B -m unittest discover -s tests -p test_wiener.py -v
```

- `test_noisy_pair` reproduce la tabla con tolerancia absoluta de $10^{-12}$
  en las imágenes. `test_laplacian_matches_spatial_stencil` compara el
  laplaciano con la DFT del núcleo en una rejilla de 3 × 4.
- `test_complex_adjoint_and_constant_penalty` usa $Y=3+i$, $H=(1+i)/2$,
  $L=1+i$ y $\beta=1/4$. Ambas ecuaciones dan $G=(1-i)/2$ y $\widehat X=2-i$
  con $\gamma=1/2$. `test_undo_circular_shift` comprueba la fase al deshacer
  un desplazamiento de una columna.
- `test_denominator_threshold_and_regularized_zero` usa
  $H=[0,10^{-7},10^{-6},-2\cdot10^{-6}]$. Con γ = 0 protege las tres
  primeras frecuencias, incluida la igualdad con el umbral. Con γ = 1
  protege cero frecuencias.
