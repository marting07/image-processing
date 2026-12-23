# Señales y sistemas a partir de una imagen

Abre **Ondas RGB** o la [referencia local de Lena](../README.md).
Elige un píxel en el visor y pulsa **Señales**. Si estás en Experimentos
se toma la entrada del paso actual. **Volver** conserva la selección del
visor, el original, la cadena y el resultado anterior. La práctica produce
secuencias reales y complejas para inspección. No convierte la salida 1D
en una imagen.

## Seguir un perfil

1. En **Perfil de imagen**, selecciona la fila 256, X = 256 y **Gris**
   sobre una referencia de 512 × 512. Cada intensidad es el promedio
   RGB redondeado. El trazo turquesa sobre la foto delimita la región.
   Para recorrerla usa el deslizador, las flechas con el deslizador
   enfocado o arrastra sobre una gráfica. Las coordenadas de la foto
   cambian junto con la lectura de las dos gráficas.
2. En **Primera diferencia** la salida es x[n] − x[n−1]. Compara las
   columnas 255 y 256. La caída de intensidad genera un valor negativo.
   En **Media causal** intervienen la muestra actual y las dos anteriores.
   Al seleccionar **Columna** se avanza hacia abajo. Prueba cambiar el
   canal para seguir la misma región en rojo, verde y azul.
3. Selecciona **Hasta 33 px** y vuelve a elegir (256, 256). Los índices
   0…32 representan las posiciones 240…272. El paso espacial es un píxel.
   El primer índice de cada tramo inicia un sistema en reposo con ceros
   antes del tramo. Un salto inicial puede proceder de ese borde.
4. Activa **Partes par e impar**. El índice central se denomina ahora
   n = 0. En n = 3, compara las posiciones 259 y 253. La mitad de la suma
   da la parte par y la mitad de la diferencia da la impar. Al sumarlas
   se recupera el valor en 259. La parte impar debe anularse en el centro.

El tramo se centra en el punto elegido y se desplaza hacia el interior
en los bordes. Con longitudes pares, la práctica de paridad usa una muestra
menos para conservar un centro entero y mantener el píxel seleccionado.
La vista admite hasta 2049 muestras contiguas. Por encima de 201 une los
puntos con segmentos para facilitar la lectura. Los datos siguen siendo
discretos y se pueden consultar individualmente. La escala vertical se
ajusta por gráfica. Se conservan los valores de salida negativos y mayores
que 255.

**Caso sintético.** Usa (255, 255, 0) en
[la prueba de perfiles](../tests/test_signal_study.py). Se obtienen
(255, 0, −255) por diferencia, (85, 170, 170) por media y
(255, 318.75, 79.6875) por recurrencia. El umbral inclusivo en 128 da
(1, 1, 0). El [capítulo 2](senales.md) detalla el muestreo y la paridad.

## Comparar la función y las muestras

En **Señales básicas**, conserva Δt = 100 ms y alterna sinusoide,
exponencial compleja, impulso y escalón sobre los mismos ejes de −2 a 2 s
y de −20 a 20 muestras. La gráfica superior aproxima la función mediante
16 pasos por intervalo. La inferior dibuja muestras con sus tallos. La
selección se ajusta al múltiplo de Δt más próximo. La tabla muestra hasta
cinco valores de la salida en torno a la selección.

- Prueba A = 3, f = 2 Hz, fase −π/2 y Δt = 25 ms. En n = 5 y 15 se
  obtienen 3 y −3. En la exponencial compara las componentes en cuadratura.
- Para el impulso, el rectángulo continuo tiene ancho Δt y altura 1/Δt.
  El gráfico inferior muestra la masa de cada intervalo centrado en nΔt.
  Al cambiar el ancho, la masa en cero sigue valiendo 1. En el escalón
  comprueba el mismo impulso mediante primera diferencia.
- En **Periodo discreto · 2.3.2**, compara los pasos de 100, 200 y 300 ms.
  El visor muestra dos periodos discretos completos y su extremo final.
  El punto central debe estar en n = 100, 50 y 100 respectivamente.
  La [derivación](senales.md#s232) explica por qué el último caso tarda
  tres vueltas del coseno en volver al máximo inicial.

## Contrastar sistemas

En **Sistemas**, empieza con doce muestras. Las dos series pueden ocupar
la misma posición. La tabla y las leyendas conservan ambos valores.

| Pregunta | Práctica | Comprobación |
| --- | --- | --- |
| ¿Hay inversa? | Ganancia y saturación | Duplicar y dividir por dos recupera x. Tras saturar en 4, las entradas 3 y 4 se vuelven indistinguibles. |
| ¿Se necesita el futuro? | Retardo y anticipo | En n = 6, ambas entradas valen 3 y comparten pasado. El retardo da 2 en ambas. El anticipo da 4 y 7. |
| ¿Hay una cota independiente del tiempo? | Acumulador | Con 32 unos, la suma móvil termina en 3 y la acumulada en 32. Aumenta la longitud y compara. |
| ¿Se conserva la suma? | Diferencia y umbral | En n = 1 las entradas valen 2 y 1. El umbral de 3 da 1 sobre la suma y 0 al sumar las salidas. |
| ¿Importa el orden del retardo? | Diferencia, suma móvil y límite fijo | En n = 1 sumar desde k = 1 después de retardar da 1. Retardar después de sumar da 0. |
| ¿Coincide la expansión? | Recurrencia y serie | Con δ[n−1] y reposo inicial, ambas rutas comienzan por 0, 1, 1/4 y 1/16. |
| ¿Conmuta la matriz? | Diferencia y repetición | Las matrices 3 × 3 usan (2, 5, 1). Repetir la primera muestra da (0, 0, 0) y (0, 2, 2) según el orden. |

El [capítulo 3](sistemas.md) distingue la prueba general de los ejemplos
en ventanas finitas. En la interfaz, la suma móvil usa tres muestras.
En el ejemplo 3.3.2 de la guía se usa también una ventana de dos.

## Repetir las comprobaciones

Desde el [entorno de validación](validacion.md) ejecuta

```sh
QT_QPA_PLATFORM=offscreen python -B -m unittest tests.test_signals tests.test_systems tests.test_signal_plot tests.test_signal_study tests.test_signals_window -v
python -B -m validation.reference
```

Para repetir el recorrido con la fotografía local de 512 × 512, añade
`--lena` al último comando. La validación comprueba el perfil rojo, la
reconstrucción por paridad, los tres periodos, el anticipo y la conservación
del experimento. Los casos publicados emplean solo datos sintéticos.
