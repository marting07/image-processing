# Etapa 9 · Filtrado espacial y frecuencial

¿Se obtiene el mismo suavizado al promediar vecinos y al multiplicar
coeficientes de Fourier? La comparación requiere el mismo núcleo, la misma
posición de su centro y el mismo tratamiento del borde. La práctica sigue
las secciones 5.8 y 7.1 a 7.3 de los [apuntes de Félix Calderón](temario.md).
Se añade una máscara gaussiana para comparar transiciones suaves.

Para comprobar la [ganancia de cada filtro](ganancias-9b.md) y pasar
a la selección de frecuencias y direcciones, abre [Bandas 9B](laboratorio-9b.md)
desde Fourier.

Para estudiar cómo se invierte un desenfoque con ruido y qué ocurre
cuando su respuesta es nula, abre [Wiener 9C](laboratorio-9c.md) desde Fourier.

## Experimento con Lena

1. Abre [Lena local](../README.md#ejecutar-el-laboratorio) y entra en
   **Experimentos → Fourier**. Usa gris, la imagen completa y FFT. También
   puedes elegir R, G o B. Cada ejecución procesa un solo plano de hasta
   512 × 512, sin cambiar la escala. Si la copia local falta, usa **Ondas RGB**.
2. En [Fourier](fourier.md) fija u = 28 y v = 14. Pulsa **Filtrado…**.
   Aparece el resultado binomial de 5 × 5. Selecciona **9 × 9** y pulsa
   **Aplicar**. Compara las plumas del sombrero con el contorno de la cara.
   ¿Qué cambia al aumentar la ventana? El radio seleccionado en 512 × 512
   es aproximadamente 0,06114 ciclos por píxel.
3. Activa **Comparar con espacial**. La vista superior izquierda cambia de
   la entrada a la convolución. La inferior sigue mostrando la inversa.
   Pulsa sobre una imagen para leer ambos valores antes del redondeo.
   Compara el error máximo y repite con **Media**. Las vistas de cada
   columna comparten zoom y selección.
4. Pasa a **Pasa altas** y pulsa **Aplicar**. Busca un borde y una zona
   lisa. Una respuesta nula aparece como gris 128. Verifica que las
   lecturas de bajas y altas de un mismo píxel sumen la entrada antes de
   cuantizar. **Ver cálculo de G = H · F** muestra el producto complejo
   y la contribución de esa frecuencia al píxel elegido.
5. Vuelve a **Pasa bajas** y prueba **Ideal**, **Gaussiano** y **Butterworth**
   con 0,060 ciclos por píxel. Aplica cada cambio. Observa la transición de
   la máscara y busca oscilaciones cerca de los bordes. Con Butterworth
   sube el orden de 2 a 8. El corte abrupto ideal descarta por completo
   la frecuencia seleccionada. Los otros dos filtros la atenúan.
6. **Volver a Fourier** conserva el experimento previo. Para continuar
   con el plano filtrado, pulsa **Usar vista de 8 bits como entrada**.
   Esta acción reemplaza la entrada activa por el plano visible, incluidos
   el desplazamiento de altas y la saturación. Se ofrece únicamente desde
   Experimentos con la imagen completa. **Restablecer** recupera el original.

## Dos rutas para un mismo núcleo

Para una imagen de M filas y N columnas, sean a[k] los pesos simétricos
de una ventana impar centrada en k = 0 y S su suma. La media usa unos.
El binomial usa la fila de Pascal correspondiente al tamaño menos uno.
El [cálculo espacial](../image_processing/operations/spatial_filter.py)
hace dos pasadas y divide al final.

```text
b[y,x] = Σj Σk a[j] a[k] f[(y−j) mod M, (x−k) mod N] / S²
A(t)   = (a[0] + 2 Σk>0 a[k] cos(2πkt)) / S
H[v,u] = A(fx) A(fy)
G[v,u] = H[v,u] F[v,u]
g      = DFT⁻¹(G)
```

Las frecuencias fx y fy son los índices con signo divididos entre N y M,
respectivamente. La simetría cancela los senos. El [cálculo frecuencial](../image_processing/operations/frequency_filter.py)
usa la ganancia con su signo. Para la media de tres muestras y fx = 1/2,
A = (1 + 2 cos π)/3 = −1/3. Usar el valor absoluto invertiría el signo
del aporte. El error mostrado es el máximo de |b − g| en todo el plano,
incluida la parte imaginaria residual de g.

La DFT supone repetición periódica. Un vecino que cruza el borde izquierdo
entra por el derecho, incluso si la ventana supera el ancho de la imagen.
Los otros bordes de [Vecindades](vecindades.md) pueden dar resultados
diferentes cerca del marco. En un recorte se repite solo la región elegida.

## Máscaras radiales y escalas

Sea D = √(fx² + fy²). El parámetro c va de 0,001 a 0,710 ciclos por píxel.
Las tres máscaras se definen directamente en frecuencia.

| Pasa bajas | Ganancia H | Valor en D = c |
| --- | --- | --- |
| Ideal | 1 para D ≤ c y 0 fuera | 1 |
| Gaussiano | exp(−D² / (2c²)), con σ = c | ≈ 0,6065 |
| Butterworth | 1 / (1 + (D/c)²ⁿ), con orden n de 1 a 8 | 0,5 |

En las cinco familias, la respuesta pasa altas es 1 − H. Su salida
equivale a la entrada menos el pasa bajas. Una constante se anula y
la suma de las bandas recupera la entrada salvo error numérico.

La vista de respuesta muestra 255 |H| y el espectro usa
255 log(1 + |G|) / log(1 + |F[0,0]|). Para una entrada negra el espectro
se muestra negro. La continua aparece en el centro de ambas vistas.
El inspector conserva los índices naturales. La inversa trabaja con G
complejo en orden natural. En modo de comparación usa la FFT.

La salida muestra la parte real, con 128 sumado solo en altas. Las vistas
se redondean al entero más próximo, con empates hacia arriba y tolerancia
de 10⁻⁹ en el empate, y se saturan entre 0 y 255. La comparación usa los
valores originales de doble precisión.

## Caso a mano

Pon 180 en [0,0] de una matriz de ceros de 5 × 5. La media de 3 × 3 da
20 en nueve posiciones, incluida [4,4]. En altas, [0,0] vale 160 y se
muestra como 255 por saturación. En [4,4] vale −20 y se ve como 108.
El centro permanece en cero y se muestra como 128.

Las pruebas cubren [bordes](../tests/test_spatial_filter.py),
[ganancias](../tests/test_frequency_filter.py), [comparación y redondeo](../tests/test_filtering.py),
[aporte a la inversa](../tests/test_filter_detail.py) y
[encadenamiento y cancelación](../tests/test_filter_window.py).
El [recorrido del laboratorio](validacion.md) comprueba ambas bandas en 512 × 512.
