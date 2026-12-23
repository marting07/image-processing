<a id="s625"></a>
# 6.2.5 · Compresión con la transformada discreta del coseno

La figura 6.17 de Calderón compara cuatro reconstrucciones y sus máscaras
globales al conservar 100, 80, 25 y 10 % de las bajas frecuencias.
El [motor](../image_processing/operations/dct_compression.py) reproduce ese
experimento con `global_only`. La etapa 8D añade una segunda pregunta con
`compare`. Si se conserva la misma cantidad de posiciones, ¿qué cambia al
transformar cada bloque de 8 × 8 por separado?

## Qué se conserva

Partimos de un plano gris de 8 bits con 1 a 512 muestras por eje. Para que
las dos rutas compartan el soporte, extendemos abajo y a la derecha hasta
múltiplos de ocho. Aplicamos [reflexión](../image_processing/operations/neighborhood.py)
sin repetir el extremo. Si solo hay una muestra, la repetimos. El plano
extendido $X$ tiene $H$ filas y $W$ columnas.

Con las bases ortonormales de la [DCT-II](../image_processing/operations/dct_planes.py),
la transformación global y la recuperación con una máscara binaria $M$ son

$$
C=B_H X B_W^T, \qquad
\widehat X=B_H^T (M\odot C) B_W.
$$

El producto es elemento a elemento. La máscara visible representa uno en
blanco (255) y cero en negro. En la ruta por bloques se aplica la misma
fórmula con $H=W=8$ a cada bloque sin solapamiento y se reúnen los resultados
en su posición de origen. La continua ocupa la esquina superior izquierda
de cada espectro. Para definir bajas frecuencias elegimos diagonales por
$v+u$ creciente, con desempate por fila $v$ creciente. Las seis primeras
posiciones $(v,u)$ son $(0,0),(0,1),(1,0),(0,2),(1,1),(2,0)$.
En rectángulos se ordenan índices, sin corregir por la longitud de cada eje.

Para un porcentaje entero $p$ de 1 a 100, usamos
$k(N)=\lfloor (Np+50)/100\rfloor$. La figura global conserva $k(HW)$
posiciones. La comparación conserva $k(64)$ en cada bloque y
$K=k(64)HW/64$ en el espectro global. Así se cuentan incluso las posiciones
seleccionadas cuyo coeficiente vale cero. La fracción $K/(HW)$ mide posiciones
retenidas. Para estimar el tamaño de un archivo faltaría cuantizar y codificar.

## Cómo leer el error

Por ortonormalidad, multiplicar por las bases conserva la suma de cuadrados.
Al restar la reconstrucción solo quedan los coeficientes descartados. Sumando
sobre el soporte extendido completo, o sumando las identidades de los bloques,

$$
\|X-\widehat X\|_F^2=\sum_{M=0} C_{vu}^2,
\qquad E=\frac{\sum_{M=1} C_{vu}^2}{\sum C_{vu}^2}.
$$

La fracción de energía retenida $E$ queda indefinida en un plano negro.
Las máscaras son anidadas, de modo que al aumentar el presupuesto el error
cuadrático total solo puede bajar o permanecer igual, salvo redondeo.
El recorte del borde puede romper esa monotonía en el área original.

Para medir la calidad recortamos al tamaño original $h\times w$ y restamos
cada píxel original de su reconstrucción en doble precisión, sin saturar ni
redondear. De esas diferencias $d$ obtenemos el máximo absoluto,
$\mathrm{RMSE}=\sqrt{\sum d^2/(hw)}$ y
$\mathrm{PSNR}=20\log_{10}(255/\mathrm{RMSE})$ en dB. Solo el error
exactamente cero da infinito. Para una fila $[0,10,50]$ la reflexión produce
$[0,10,50,10,0,10,50,10]$. Con 1 % queda únicamente la continua, por lo
que la inversa vale 17.5 en los tres píxeles originales y el máximo es 32.5.

## Experimento reproducible

Desde la raíz, en el entorno del proyecto, ejecutar el siguiente ejemplo.
La rampa tiene una discontinuidad al rebasar 255 y dos bloques contiguos.
Cada fila impresa muestra el porcentaje, la ruta, el número de posiciones,
el RMSE, el error máximo, el PSNR y la fracción de energía.

```bash
python -B - <<'PY'
import numpy as np
from image_processing.operations.dct_compression import compare, global_only, prepare

x = np.array([[(16*i + 11*j) % 256 for i in range(16)] for j in range(8)],
             dtype=np.uint8)
data = prepare(x)
for p in (100, 80, 25, 10):
    results = (global_only(data, p), *compare(data, p))
    for name, r in zip(("Figura", "Global", "Bloques"), results):
        print(p, name, r.count, r.rmse, r.maximum, r.psnr, r.energy)
PY
python -B -m unittest discover -s tests -p test_dct_compression.py -v
```

| Solicitud | Figura 6.17, posiciones de 128 | RMSE figura | Por bloque | Fracción común | RMSE global | RMSE bloques |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 % | 128 | < 10⁻⁹ | 64 | 100 % | < 10⁻⁹ | < 10⁻⁹ |
| 80 % | 102 | 14.71885 | 51 | 79.6875 % | 14.71885 | 14.58729 |
| 25 % | 32 | 28.57682 | 16 | 25 % | 28.57682 | 29.80506 |
| 10 % | 13 | 37.61045 | 6 | 9.375 % | 37.95814 | 38.01738 |

Al 10 % por bloques se retiene el 93.27 % de la energía y se obtienen
16.53 dB. El máximo de 140.44 revela que puede haber errores locales grandes.
El resultado llega a −33.04 antes de convertir a gris visible. Al 80 % los
bloques reducen ligeramente el RMSE y al 25 % ocurre lo contrario.
Las [pruebas](../tests/test_dct_compression.py) comprueban los presupuestos,
el orden de las máscaras, los bordes y la identidad de energía para cada
porcentaje entero en la rampa. La tolerancia absoluta es 10⁻⁹ para intensidades
y 10⁻¹² para la fracción de energía.
