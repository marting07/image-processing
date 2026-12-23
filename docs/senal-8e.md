# Haar en una dimensión · Etapa 8E

<a id="s63"></a>
## 6.3 · Dos filtros y un submuestreo

El [motor 1D](../image_processing/operations/wavelet.py) aplica los filtros
de Haar del ejemplo de Calderón. Para leer las ecuaciones 6.37 y 6.38 con
el signo del cuadro 6.5, tomamos los índices de filtro `k = 0, −1`.
Así, `x[2i − k]` recorre el par contiguo `u = x[2i]`, `v = x[2i+1]`.
Avanzamos de dos en dos. Cada salida tiene la mitad de las muestras.

| Rama | Pesos en orden de lectura | Resultado |
| --- | --- | --- |
| Baja, aproximación | ½, ½ | A[i] = (u + v)/2 |
| Alta, detalle | ½, −½ | D[i] = (u − v)/2 |

El par (0, 1) da A = 0,5 y D = −0,5. Una constante produce detalles nulos.
En cada nivel se filtra solo la aproximación anterior. Por inducción, cada
valor de Aⱼ promedia un bloque de 2ʲ muestras originales. La fila completa
se guarda en orden Aⱼ, Dⱼ, …, D₁. Las bandas de detalle previas quedan intactas.

Con la semisuma, A² + D² = (u² + v²)/2. El motor 2D utiliza pesos de
magnitud 1/√2 para conservar energía. Para llevar una banda 1D de nivel j
a esa escala ortonormal se multiplicaría por (√2)ʲ. Los umbrales de esta
práctica se expresan en la escala del cuadro.

Se exige una secuencia real finita de longitud N positiva y un entero L ≥ 1
con N divisible por 2ᴸ. Se permite el último par de dos muestras para llegar
al promedio global cuando N = 2ᴸ. No hay extensión ni recorte de bordes.
Cada sentido devuelve L filas inmutables sin repetir la entrada. Guardar la
traza cuesta N × L valores. Se trabaja en doble precisión sin cuantizar.
En las [pruebas](../tests/test_wavelet.py) los datos de los cuadros se
comparan exactamente y la señal senoidal de longitud 24 admite error absoluto
de 10⁻¹² por muestra en cada reconstrucción.

<a id="s631"></a>
## 6.3.1 · La última muestra cambia el promedio

En el [visor de señales](../image_processing/app/wavelet_signal.py) selecciona **Última muestra** 16, **Niveles** 3 y **Umbral T** 0.
Cada fila de esta tabla se obtiene de la anterior. Por ejemplo, 56 y 40
aportan 48 a la primera mitad y 8 a la segunda.

| Fila | Aproximación | Detalles de grueso a fino |
| --- | --- | --- |
| Entrada | 56, 40, 8, 24, 48, 48, 40, 16 | — |
| X₁ | 48, 16, 48, 28 | 8, −8, 0, 12 |
| X₂ | 32, 38 | 16, 10 · 8, −8, 0, 12 |
| X₃ | 35 | −3 · 16, 10 · 8, −8, 0, 12 |

El cuadro 6.5 termina en 16 y coincide con el cuadro 6.6 y el ejemplo
de compresión. El enunciado de 6.3.1 termina en 10. Cambia la última
muestra a 10 para obtener A[3] = 25 y D[3] = 15 en el primer nivel
y `[34.25, -2.25, 16, 11.5, 8, -8, 0, 15]` en el tercero. La media baja en
6/8 = 0,75. Ambos casos se reconstruyen exactamente.

<a id="s632"></a>
## 6.3.2 · Síntesis por niveles

Si A = c(u + v) y D = c(u − v), sumar y restar las ecuaciones da
u = (A + D)/(2c) y v = (A − D)/(2c) para c ≠ 0. Aquí c = ½. Se intercalan
A + D y A − D en las posiciones par e impar. Con 35 y −3 se recuperan
32 y 38. Desde X₃ se visitan X₂, X₁ y la entrada del cuadro 6.6. Prueba
también L = 1 y 2 con T = 0 para invertir cada prefijo de la tabla.

Como control del borde, un impulso unitario en la octava posición produce
`[0.125, -0.125, 0, -0.25, 0, 0, 0, -0.5]`. El último detalle negativo
devuelve el impulso al índice 7 al sintetizar.

<a id="s633"></a>
## 6.3.3 · Compresión con umbral duro

Vuelve a 16 y tres niveles. Alterna los botones de umbral y compara las
curvas. El umbral duro anula los detalles con |D| ≤ T para T finito y
no negativo. Conserva todos los valores de A_L, incluso si son pequeños.
El conteo incluye la aproximación y excluye ceros ya presentes. Mide
cuántos valores quedan distintos de cero. Para medir bytes haría falta
definir cómo se codifican sus posiciones y amplitudes.

| T | Coeficientes después del umbral | Reconstrucción | No nulos | RMSE |
| ---: | --- | --- | ---: | ---: |
| 0 | 35, −3, 16, 10, 8, −8, 0, 12 | 56, 40, 8, 24, 48, 48, 40, 16 | 7/8 | 0 |
| 4 | 35, 0, 16, 10, 8, −8, 0, 12 | 59, 43, 11, 27, 45, 45, 37, 13 | 6/8 | 3 |
| 9 | 35, 0, 16, 10, 0, 0, 0, 12 | 51, 51, 19, 19, 45, 45, 37, 13 | 4/8 | √41 ≈ 6,403124 |

El RMSE es la raíz del promedio de los errores al cuadrado sobre las ocho
muestras. Con T = 4 desaparece el detalle −3 y cada mitad cambia en tres
unidades en sentidos opuestos. Con T = 9 desaparecen además los detalles
8 y −8. Las dos primeras parejas se vuelven constantes.

### Reproducción desde la raíz del repositorio

Con el entorno del proyecto activo, ejecuta las comprobaciones y examina
las filas numéricas sin abrir Qt.

```sh
python -B -m unittest discover -s tests -p 'test_wavelet.py' -v
python -B - <<'PY'
from image_processing.operations import wavelet as w

for last in (16, 10):
    x = w.TABLE_65_SIGNAL[:-1] + (last,)
    rows = w.haar_analysis(x, 3)
    print(rows)
    for t in (0, 4, 9):
        c = w.threshold_details(rows[-1], 3, t)
        steps = w.haar_synthesis(c, 3)
        print(t, c, steps, w.count_nonzero(c), w.signal_rmse(x, steps[-1]))
PY
```
