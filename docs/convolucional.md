# Etapa 20C · Red convolucional

Abre **Lena → Visión II → Red convolucional** (Ctrl+Shift+L) y elige **Dígitos de prueba**. Los vecinos de la
[20A](digitos.md) y el perceptrón de la [20B](perceptron.md) fallan cuando el dígito se mueve una columna. ¿Puede
la forma de la red evitarlo sin enseñarle ejemplos desplazados?

Un filtro es una neurona que solo mira una ventana de 3 × 3 y recorre la imagen con los mismos pesos. Si el dígito
se mueve, su respuesta se mueve con él. Después se toma el máximo de cada zona y se olvida en qué lugar estaba.

## Seis experimentos

Empieza con 1000 muestras fijas, 16 filtros, el máximo por todo el ancho y la prueba sin desplazar.

1. **Sin desplazar.** La red acierta 95,3 % con 810 pesos. El perceptrón daba 93,8 % con 2410 y los vecinos, 95,9 %
   con todas las muestras guardadas.
2. **Una columna.** Desplaza la prueba. El acierto se mantiene en 95,3 %. Los vecinos bajaban a 58,5 % y el
   perceptrón a 43,6 %. Ninguna muestra de entrenamiento se desplazó.
3. **Dos columnas.** A la derecha baja a 90,4 %, porque algunos dígitos pierden tinta al salirse de la cuadrícula. A la
   izquierda da 95,4 %.
4. **Zonas pequeñas.** Cambia **Máximo por** a 2 × 2. Sin desplazar da 94,7 %, pero una columna lo baja a 61,4 %. La
   convolución sola no basta. La tolerancia depende del ancho de la zona.
5. **Zonas pequeñas y muestras desplazadas.** Con 2 × 2 y **Desplazadas** vuelve a 94,1 % con una columna.
   Con dos columnas cae a 66,0 %.
6. **Menos filtros y más muestras.** Con 4 filtros y 210 pesos acierta 91,1 %. Con 16 filtros y 3000 muestras
   llega a 97,7 %. Los vecinos daban 98,1 %.

| Con 1000 muestras fijas | Pesos o números | Prueba | Una columna |
| --- | --- | --- | --- |
| Vecinos (20A) | 64 000 | 95,9 % | 58,5 % |
| Perceptrón (20B) | 2410 | 93,8 % | 43,6 % |
| Filtros con máximo 2 × 2 | 2730 | 94,7 % | 61,4 % |
| Filtros con máximo por todo el ancho | 810 | 95,3 % | 95,3 % |

## Método

La entrada es la cuadrícula dividida entre 16, con ceros alrededor. El [motor](../image_processing/operations/convolution_network.py)
calcula

```text
r_f(p) = Σᵢ u_fᵢ x(p + i) + b_f         ventana de 3 × 3 centrada en p
h_fz   = máx(0, máx de r_f(p) en la zona z)
zₖ     = Σ_fz vₖ_fz h_fz + cₖ            pₖ = softmax(z)
E      = −ln p_c
```

No se invierte el filtro, así que la operación es la correlación del [laboratorio 7C](laboratorio-7c.md). En redes se
llama convolución. Como los pesos se aprenden, invertirlos no cambiaría nada.

Las zonas tienen siempre dos filas. Con todo el ancho hay cuatro zonas por filtro, una por cada par de filas. La red
conserva la altura aproximada de cada trazo y olvida su columna.

### Gradientes

La salida es la del perceptrón, con δₖ = pₖ − [k = c]. Para los filtros, sea q la ventana ganadora de la zona z.

```text
ε_fz = Σₖ δₖ vₖ_fz              si h_fz > 0, y 0 en otro caso
∂E/∂u_fᵢ = Σ_z ε_fz x(q + i)    ∂E/∂b_f = Σ_z ε_fz
```

Solo aporta la ventana ganadora, porque un cambio pequeño en las demás no altera el máximo. Las aportaciones de las
zonas se suman porque comparten los pesos. La práctica compara todos los gradientes con diferencias finitas, como
en la 20B. La diferencia máxima ronda 3 · 10⁻¹¹.

### Decisiones numéricas

- **Sesgo inicial.** El de los filtros es aleatorio. Con sesgo 0 una zona en blanco respondería justo 0, donde ReLU no
  tiene derivada, y la comparación con diferencias finitas fallaría.
- **Empates.** Si dos ventanas de una zona empatan, gana la primera.
- **Entrenamiento.** Son 10 épocas con paso 0,03. El orden aleatorio, la época conservada y la semilla fija siguen la
  20B.

## Filtros

Selecciona un dígito. Las tarjetas muestran los dos filtros que más suman a la clase asignada y su respuesta en cada
píxel. En el filtro, el gris medio es un peso nulo, lo claro suma y lo oscuro resta. En la respuesta, lo claro es
mayor. Desplaza la prueba y mira cómo se mueve la respuesta.

## Caso comprobable a mano

Una imagen de una fila, 0 1 1 0, y un filtro que resta el píxel izquierdo al central.

- Las respuestas son 0, 1, 0 y −1. El máximo es 1 y gana la segunda ventana.
- Con la imagen 0 0 1 1 el máximo también es 1 y gana la tercera. La salida no cambia.

Con dos clases de pesos (1, 0) y (−1, 2) y la primera como verdadera

- Las salidas son 1 · 1 + 0 = 1 y −1 · 1 + 2 = 1. Las probabilidades valen 0,5.
- δ = (−0,5, 0,5) y ε = −0,5 · 1 + 0,5 · (−1) = −1.
- La ventana ganadora contiene 0, 1, 1 en su fila central. Con paso 0,1 esa fila del filtro pasa de (−1, 1, 0) a
  (−1, 1,1, 0,1) y el sesgo, a 0,1.
- Las salidas pasan a (1,05, 0,05) y (−1,05, 1,95). El nuevo máximo es 1,3 y la primera clase sube a 0,696.

La [prueba](../tests/test_digit_convolution.py) repite estas cuentas. También comprueba que un trazo da los mismos
máximos al moverse mientras no pierde tinta por el borde.

## Límites

- Tolera desplazamientos horizontales. No se ha medido con giros, cambios de tamaño ni movimientos verticales.
- Con el máximo por todo el ancho la red no sabe si un trazo estaba a la izquierda o a la derecha. En diez trazos simulados
  leyó bien siete y confundió el 0 y el 6 con el 4. Con zonas de 2 × 2 leyó nueve. Son muy pocos para compararlas.
- Otra semilla puede cambiar el acierto alrededor de un punto. Los 0,6 puntos de ventaja de los vecinos sin
  desplazar no son concluyentes.
- Entrenar tarda unos 10 segundos con los valores iniciales y unos 20 con 3000 muestras.

```sh
python -B -m unittest discover -s tests -p 'test_digit_convolution*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
