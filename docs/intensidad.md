# Etapa 3 · Intensidad e histogramas

¿Cuándo pierde detalle una imagen? Compara los píxeles de la entrada y la
salida y observa cuántos caen en cada nivel de intensidad. Los ejercicios de
rango lineal y sigmoide siguen el apartado 1.2.1 de los [apuntes de Félix
Calderón](temario.md).

## Explorar Lena

El laboratorio busca `~/Pictures/image-processing/lena.jpg` al arrancar sin
argumentos. Si la muestra está disponible, **Lena** vuelve a abrirla y empieza
una cadena nueva. Puedes usar cualquier otra foto con **Abrir imagen**.

1. Entra en **Experimentos** y activa **Histogramas**. Con una imagen de
   512 × 512, los totales R, G y B deben ser 262 144 cada uno. Selecciona
   **Rojo** y mueve el puntero sobre una barra. Ambas gráficas indican el
   conteo del mismo nivel. Cambiar el canal de la gráfica conserva la imagen.
2. Selecciona **Contraste**, fija 140 % y pulsa **Aplicar**. Observa qué
   sucede en los extremos 0 y 255. Activa **Log** para ver mejor los niveles
   poco frecuentes. Cada gráfica ajusta su altura al pico de sus canales
   visibles. Para comparar cantidades exactas, usa las lecturas del cursor.
3. Pulsa **Gris → Aplicar → Usar resultado como entrada**. La nueva entrada
   es el promedio de los canales de la foto original, pues el paso 2 dejó
   el contraste como resultado independiente.
4. Prueba **Rango 10–50** y pulsa **Aplicar**. El histograma queda confinado a
   41 niveles posibles y la imagen se oscurece. Mantén el gris como entrada.
5. Selecciona **Sigmoide** y compara β = 10 con β = 100. La transición se
   concentra alrededor de la intensidad central. Compara ahora con **Umbral**
   en 128. Solo el umbral garantiza dos valores posibles, 0 y 255.
6. **Restablecer** recupera el RGB original. Aplicar el umbral directamente a
   RGB permite hasta ocho colores porque cada canal se decide por separado.

En una vista previa con muestreo, los totales corresponden a las muestras
visibles. **Aplicar** vuelve a contar la imagen completa. Ocultar las gráficas
interrumpe el conteo pendiente y deja intacta la operación de imagen.

## Comprobar las fórmulas a mano

Sea `v` una muestra de 0 a 255. Se redondea una sola vez, con los medios
hacia arriba. Los resultados fuera del intervalo se saturan a 0 o 255.

| Método | Regla | Ejemplo |
| --- | --- | --- |
| Contraste porcentual | `128 + (v − 128) × p / 100`, con p entre 0 y 300 | Con p = 200, 60 pasa a 0 tras saturar, 128 permanece y 200 pasa a 255. |
| Rango 10–50 | `10 + 40 × v / 255` | 0, 128 y 255 pasan a 10, 30 y 50. |
| Sigmoide | `x = 2v / 255 − 1` y `255 / (1 + exp(−βx))`, con β entre 0 y 100 | Con β = 100, 127 pasa a 103 y 128 a 152. |
| Umbral | 255 si `v ≥ t`, 0 en otro caso | Con t = 128, 127 da 0 y 128 da 255. |
| Promedio gris | `(R + G + B) / 3` | El rojo puro da 85. |

El [motor puntual](../image_processing/operations/point.py) calcula 256
entradas de cada tabla mediante aritmética escalar. La sigmoide usa
`math.exp` para la exponencial. El [histograma](../image_processing/operations/histogram.py)
reserva 256 contadores por canal, recorre los píxeles y suma uno en la
posición de cada muestra. Para `[127, 128, 129]` hay un conteo en cada uno
de esos tres niveles. Tras aplicar umbral 128, hay uno en 0 y dos en 255.
La suma sigue siendo tres. La escala Log dibuja `log(1 + conteo)` y conserva
los enteros originales.

Las [pruebas del motor](../tests/test_intensity.py) verifican los límites y
la cancelación. Las [pruebas de interfaz](../tests/test_intensity_window.py)
verifican el encadenamiento, la saturación de 250 + 20 a 255 y el descarte de
respuestas anteriores. Todas usan datos sintéticos.
