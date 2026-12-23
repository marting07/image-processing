# 9D · Mediana y morfología

Abre **Filtros 9D** en la barra principal. Usa [Lena local](../README.md#ejecutar-el-laboratorio)
o genera **Ondas RGB**. Las cuatro vistas siguen el mismo píxel y comparten
zoom y desplazamiento. El panel derecho explica qué valores intervienen.
Puedes procesar el gris o un canal R, G o B. Las coordenadas (x, y) se
refieren al plano visible, con origen en la esquina superior izquierda.

## 7.9 · Mediana y media

1. Para repetir la configuración de la figura 7.26 de Calderón elige gris,
   **3 × 3** y **1 %** de sal y pimienta. El laboratorio usa la semilla 79
   para poder repetir la realización. La referencia y el resultado de
   la media complementan las dos vistas de la figura.
2. Amplía el ala del sombrero. Pulsa sobre un impulso blanco o negro en
   **Sal y pimienta**. Compara cuánto se apartan la media y la mediana
   de la referencia. Localiza la muestra entre corchetes en la lista ordenada.
3. Selecciona la esquina superior izquierda. Quedan cuatro muestras útiles
   y se usa el índice 2 contando desde cero. Las rayas son posiciones
   fuera de la imagen. Cambia el tamaño a 5 × 5 y compara la misma región.
4. Prueba 5 % y 15 %. Una ventana mayor puede borrar líneas finas y
   desplazar bordes. Compara el RMSE y el detalle antes de elegir el filtro.

El [generador](../image_processing/operations/median.py) inicia un generador
local con la semilla indicada. Recorre la imagen por filas y extrae dos
uniformes p y q por píxel. Con α = porcentaje / 100, si α > 0 y p ≤ α,
asigna 0 para q < 0,5 y 255 en otro caso. El porcentaje es una probabilidad.
Los contadores incluyen los impulsos que coinciden con el nivel anterior.
Al conservar el plano, la semilla y el porcentaje, ambos filtros reciben
exactamente la misma imagen incluso al cambiar el tamaño de la ventana.

Se recorta la vecindad al dominio de la imagen. Sean n sus muestras válidas
y v la lista ordenada de mayor a menor por QuickSort manual. La mediana
es v[⌊n/2⌋], el menor de los dos valores centrales cuando n es par.
La media es Σvᵢ/n. El [laboratorio](../image_processing/lab/local_filters.py)
calcula RMSE = √(Σ(resultado − referencia)² / número de píxeles) en niveles
de gris. Conserva la media sin redondear para esa medición. Para mostrarla
y encadenarla redondea al entero más próximo, con los empates hacia arriba.

## 7.10 · Morfología binaria

1. Cambia el estudio a **Morfología binaria**. Parte de la misma entrada.
   Ajusta el umbral T a 128. La [máscara](../image_processing/operations/point.py)
   asigna blanco (255) si el nivel es ≥ T y negro (0) en otro caso.
2. Alterna **Cuadrado** y **Cruz** de 3 × 3. La cruz usa el centro y los
   vecinos axiales. Los puntos grises indican posiciones inactivas.
   El recuadro verde señala el centro. Selecciona una esquina para ver
   el exterior negro.
3. Sigue las etapas de la tabla. Observa qué ocurre con una zona blanca
   aislada, un hueco negro pequeño y los objetos que tocan el marco.

| Operación | Regla para un blanco en la salida | Panel inferior izquierdo |
| --- | --- | --- |
| Dilatación D | Al menos un blanco activo (OR) | Cambios de la máscara |
| Erosión E | Todos los vecinos activos blancos (AND) | Cambios de la máscara |
| Apertura | D(E(X)) | Erosión |
| Cierre | E(D(X)) | Dilatación |
| Borde exterior | Magnitud de X − D(X) | Dilatación |

El [motor binario](../image_processing/operations/morphology.py) aplica
el elemento centrado de lado 1, 3, 5 o 7. Ambas formas son simétricas.
Cada pasada conserva el dominio original y extiende por ceros fuera del
marco. Por eso un cierre puede perder blancos junto al límite. Para el
borde, la resta con signo de los apuntes vale −255 en los nuevos blancos
y 0 en los demás. El panel muestra el signo y el lienzo presenta la magnitud.
El contador de cambios compara la salida elegida con la máscara inicial.

## Encadenamiento y límites

En inspección se procesa el original. En **Experimentos** se parte de la
entrada activa. Elige **Mediana** o **Media**, o la operación binaria,
y pulsa **Usar como entrada** para encadenar. Por ejemplo, aplica primero
la mediana y abre de nuevo **Filtros 9D** para umbralizar la salida.
Cambiar de estudio dentro del diálogo conserva la entrada. Cerrar o
cancelar conserva el experimento anterior. Si un eje supera 512 píxeles,
se analiza el recorte central de hasta 512 × 512, sin reescalar ni encadenar.

## Controles reproducibles

Los [controles calculados a mano](controles-9d.md) siguen un escalón con dos
impulsos, un bloque con un punto aislado y una escuadra en el marco.
En [Ondas RGB de 64 × 64](../tests/test_local_filters.py), gris, semilla 79,
1 % y 3 × 3, se sortean 25 impulsos de sal y 24 de pimienta. El RMSE es
14,31966 con ruido, 5,63609 con la media y 2,49976 con la mediana.
Desde la raíz y con el entorno activo ejecuta las pruebas y el
[recorrido de 512 × 512](../validation/reference.py).

```sh
python -B -m unittest discover -s tests -p 'test_median.py' -v
python -B -m unittest discover -s tests -p 'test_morphology.py' -v
python -B -m unittest discover -s tests -p 'test_filters_9d.py' -v
python -B -m unittest discover -s tests -p 'test_local_filters*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
