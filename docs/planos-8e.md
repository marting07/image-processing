<a id="s634"></a>

# 6.3.4 · Transformada wavelet en dos dimensiones

El [motor de Haar](../image_processing/operations/wavelet_planes.py) analiza
pares contiguos a partir del índice cero. Aplica primero el filtro en cada
fila y después en cada columna. Para dos muestras consecutivas a y b,
la aproximación es L = (a + b)/√2 y el detalle es H = (a − b)/√2.
La síntesis recupera a = (L + H)/√2 y b = (L − H)/√2. Al sumar los
cuadrados se obtiene L² + H² = a² + b², de modo que cada pasada conserva
la energía. El factor 1/√2 por eje corresponde al caso ortonormal 2D de
los apuntes. La semisuma y semidiferencia de la práctica 1D usan 1/2.

Se usa el signo del filtro h impreso junto a las ecuaciones 6.39 y 6.40.
El vector `cr` del listado Java invierte ese signo al recorrer el par de
izquierda a derecha o de arriba abajo. Por eso Hx y Hy cambian de signo
respecto al listado. HH contiene dos cambios de signo que se cancelan.
La síntesis usa la misma convención que el análisis.

## Leer las cuatro bandas

Para una ventana con primera fila a, b y segunda fila c, d, los productos
de los dos filtros bajos y de los dos altos dan LL y HH. Las combinaciones
mixtas aportan los dos detalles restantes. La matriz se indexa como
`[y, x]`, con x hacia la derecha e y hacia abajo.

| Cuadrante | Banda | Coeficiente | Patrón que la aísla |
| --- | --- | --- | --- |
| Superior izquierdo | LL | (a + b + c + d)/2 | Constante |
| Superior derecho | Hx | (a − b + c − d)/2 | Franjas verticales, varían en x |
| Inferior izquierdo | Hy | (a + b − c − d)/2 | Franjas horizontales, varían en y |
| Inferior derecho | HH | (a − b − c + d)/2 | Damero |

Así, `[[1, 2], [3, 8]]` produce `[[7, -3], [-4, 2]]` en un nivel.
El siguiente nivel divide solo LL. La síntesis comienza por el último nivel,
reconstruye primero columnas y después filas y amplía el rectángulo activo
hasta recuperar todo el plano. `band_at((alto, ancho), niveles, x, y)`
devuelve el nivel y la banda de cada posición. LL pertenece siempre al
último nivel solicitado.

El plano de entrada admite de 1 a 512 filas y columnas de tipo `uint8`
o `float64` finito. La salida es una copia independiente en `float64`.
El nivel cero conserva todas las muestras. Para p niveles se requiere que
ambos ejes sean múltiplos de 2ᵖ, con p ≤ 9. El motor rechaza una división
inexacta y cualquier desbordamiento a valores no finitos. La extensión de
bordes se decide antes de llamar al motor. Cada pasada comprueba la
cancelación al iniciar cada línea.

## Reproducir los controles

Desde la raíz del repositorio, con el entorno de pruebas activo, ejecutar
`python -B -m unittest discover -s tests -p test_wavelet_planes.py -v`.
Las [pruebas](../tests/test_wavelet_planes.py) aíslan cada banda en un plano
de 4 × 6. Una constante de 3 o los tres patrones alternantes de amplitud 3
que empiezan en +3 producen 6 en toda la banda correspondiente y cero
en las demás, con tolerancia absoluta de 10⁻¹². También se verifica cada
impulso de 4 × 8 frente a las sumas de la tabla. Un impulso unitario en la
última esquina de 512 × 512 deja LL = 1/512 en el nivel 9.

Para medir el error máximo y la desviación relativa de energía antes de
cuantizar, ejecutar el siguiente código en Python.

```python
from math import fsum
import numpy as np
from image_processing.operations.wavelet_planes import wavelet2d

p = np.array([[(17*x + 13*y + x*y) % 256 for x in range(24)]
              for y in range(16)], dtype=np.uint8)

def energy(a):
    return fsum(float(v)**2 for v in a.flat)

for n in range(4):
    c = wavelet2d(p, n)
    q = wavelet2d(c, n, inverse=True)
    print(n, max(abs(float(a)-float(b)) for a, b in zip(p.flat, q.flat)),
          abs(energy(c)/energy(p)-1))
```

| Nivel | Error absoluto máximo | Desviación relativa de energía |
| --- | ---: | ---: |
| 0 | 0 | 0 |
| 1 | 1.42 × 10⁻¹³ | 3.33 × 10⁻¹⁶ |
| 2 | 2.27 × 10⁻¹³ | 6.66 × 10⁻¹⁶ |
| 3 | 2.84 × 10⁻¹³ | 8.88 × 10⁻¹⁶ |

Las tolerancias de esta prueba son 10⁻⁹ para la reconstrucción y la
comparación con la fórmula directa, y 10⁻¹² para la energía relativa.
