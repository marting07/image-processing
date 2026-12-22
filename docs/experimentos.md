# Etapa 2 · Brillo y negativo

¿Cómo cambia el negativo de un píxel si primero aumentas su brillo?
La respuesta depende de qué matriz uses como entrada.

## Práctica con un valor conocido

1. En **Generar patrón**, elige **Rampa** con ancho 256 y alto 128. En esta rampa la intensidad coincide con la columna. Selecciona en el visor la columna 100 y la fila 64.
2. Pulsa **Experimentos**. Comprueba que la lectura de la izquierda sea `[64, 100]  100`. Los índices indican fila y columna, en ese orden.
3. Fija **Brillo** en +20 y pulsa **Aplicar**. El resultado es 120. Repetir **Aplicar** mantiene 120.
4. Elige **Negativo** y pulsa **Aplicar**. La entrada sigue en 100, así que obtienes 155.
5. Vuelve a **Brillo**, comprueba el +20 y pulsa **Aplicar**. Ahora pulsa **Usar resultado como entrada**. La izquierda indica **Paso 1** y muestra 120.
6. Elige **Negativo** y pulsa **Aplicar**. Obtienes 135. **Restablecer** recupera el original y devuelve el ajuste a cero.

| Operación | Entrada | Cálculo | Salida |
| --- | ---: | --- | ---: |
| Brillo +20 | 100 | 100 + 20 | 120 |
| Negativo independiente | 100 | 255 − 100 | 155 |
| Negativo encadenado | 120 | 255 − 120 | 135 |

## Cálculo por muestra

Para cada intensidad entera `v` de 0 a 255 y un ajuste entero `d` de −255 a 255 se usan estas ecuaciones.

- Brillo con saturación → `B(v, d) = min(255, max(0, v + d))`.
- Negativo → `N(v) = 255 − v`.

En RGB se calcula cada componente por separado. Para el píxel `(250, 72, 10)`
con brillo +20 se obtiene `(255, 92, 30)`. La suma 270 se limita a 255
antes de escribir en `uint8`. El recorte pierde información. Restar después
20 deja el rojo en 235. En cambio, aplicar dos negativos consecutivos
recupera exactamente cada valor.

El [motor](../image_processing/operations/point.py) calcula a mano las 256
salidas posibles con enteros de Python. Recorre por filas los bytes de una
copia y sustituye cada muestra por el valor de su tabla. Las
[pruebas numéricas](../tests/test_point.py) cubren los extremos, las vistas
de memoria no contiguas y la cancelación.

## Cómo leer las dos vistas

**Experimentos** empieza con la imagen original, incluso cuando el visor
muestra un canal aislado. **Volver al visor** conserva la cadena. Al regresar
a Experimentos puedes continuar con la entrada activa. El atajo para alternar
es Ctrl+E (⌘E en macOS).

- **Vista previa** aparece al cambiar un ajuste. Ambos paneles toman una muestra cada `s = techo(max(alto, ancho) / 640)` píxeles por eje desde el origen. Con 641 columnas se usan las columnas 0, 2, …, 640. La lectura indica las coordenadas de la matriz completa. Este muestreo puede omitir detalles finos.
- **Aplicar** procesa todas las muestras. Solo un resultado completo y vigente habilita **Usar resultado como entrada**. El zoom, el arrastre y la selección se sincronizan entre ambos paneles.
- **Cancelar** interrumpe el cálculo pendiente y conserva la entrada. Si aparece **Anterior**, comprueba el ajuste indicado en el título. Ese resultado ya no puede encadenarse.
- Generar o abrir otra imagen inicia una cadena nueva cuando la carga termina con éxito. Un archivo inválido conserva el experimento.

Las [pruebas de la ventana](../tests/test_experiment_window.py) reproducen
la práctica con el proceso de cálculo real. Las [pruebas de estado](../tests/test_experiment.py)
comprueban también las respuestas tardías, duplicadas o de otra imagen.
