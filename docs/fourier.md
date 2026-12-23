# Etapa 8 · Fourier en dos dimensiones

¿Cómo se reparte la información de una imagen entre frecuencias?
Esta práctica de la unidad 4 de Visión I sigue los apartados 5.2, 5.3,
5.4, 5.5.12–13, 5.6 y 5.7 de los [apuntes de Félix Calderón](temario.md).

Tras calcular el plano, abre **Explorar 8B…** para estudiar los
[armónicos del perfil y los ejemplos de Calderón](laboratorio-8b.md).

Para comparar rejillas y reconstruir una fila, abre **Muestreo 8C…**
y sigue la [práctica de muestreo y aliasing](laboratorio-8c.md).

Para explorar las bases I–IV y comparar la compresión global y por
bloques, abre **Coseno 8D…** y sigue la [práctica de DCT](laboratorio-8d.md).

En **Wavelets 8E…** estudia las [subbandas de Haar](laboratorio-8e.md)
y compara su reconstrucción con ambas DCT al conservar el mismo número
de posiciones.

## Explorar Lena

1. Abre [Lena local](../README.md#ejecutar-el-laboratorio) y pulsa **Fourier**
   o **Ctrl+F**. Con 512 × 512 se calcula la FFT del plano gris completo.
   También puedes elegir un canal R, G o B. En el visor se parte del original.
   Desde **Experimentos** se estudia la entrada activa. Para analizar el
   resultado de un filtro, primero pulsa **Usar resultado como entrada**.
2. Compara **Entrada** y **Reconstrucción**. Selecciona un píxel y comprueba
   sus dos intensidades. La rueda y el arrastre sincronizan las vistas
   espaciales entre sí y las dos vistas espectrales entre sí.
3. Desactiva **Centrar espectro**. La componente continua pasa del centro
   a la esquina superior izquierda. Desactiva **Magnitud log** para ver
   cuánto domina la continua en escala lineal. Ambas opciones cambian solo
   la presentación. Se conserva la frecuencia seleccionada.
4. Pulsa sobre **Magnitud** o **Fase**, o fija los índices naturales u = 12
   y v = 6. **Ver cálculo de F(u, v)** muestra el término que aporta el
   píxel elegido y la suma del plano completo. Varía x e y para comparar
   el ángulo y los aportes real e imaginario.
5. Elige **Centro · 64 × 64** y **Comparar DFT y FFT**. Pulsa **Calcular**.
   Las dos directas reciben exactamente el mismo recorte. Examina la máxima
   diferencia entre coeficientes y los tiempos. La inversa usa la FFT en
   este modo. Para usar la suma directa también en la inversa, elige
   **DFT directa**. En 512 × 512 puede tardar decenas de segundos.
6. Pulsa **Volver**. El análisis conserva la cadena y cualquier resultado
   completo del laboratorio. Para estudiar el efecto de cada frecuencia,
   abre [Filtrado…](filtrado.md) desde un análisis completo.

## Convención

Sea f[y,x] una matriz de H filas y W columnas. Si se elige gris sobre RGB,
primero se [promedian los canales](del-archivo-al-pixel.md). Las sumas recorren
todos los índices desde cero. Se usa i² = −1.

```text
F[v,u] = Σy Σx f[y,x] exp(−2πi (ux/W + vy/H))
g[y,x] = (1/HW) Σv Σu F[v,u] exp(+2πi (ux/W + vy/H))
```

El motor calcula las transformadas de las filas y después las de las
columnas. En la inversa divide por W y H en sus respectivas pasadas.
La **DFT directa** evalúa las sumas y reutiliza los factores periódicos.
La **FFT radix 2** reordena los índices invirtiendo sus bits y combina
bloques de longitud 2, 4, 8, …, N. En cada bloque de longitud m, con
0 ≤ j < m/2, una mariposa sustituye el par (a,b) por

```text
t = exp(−2πi j/m) b
(a + t, a − t)
```

La inversa invierte el signo del ángulo. La suma directa separable requiere
un trabajo proporcional a HW(H + W). La FFT requiere un trabajo proporcional
a HW(log₂ H + log₂ W) cuando ambos ejes son potencias de dos, incluido 1.
La DFT admite también tamaños impares y rectangulares.

### Un cálculo a mano

Para la fila [0, 1, 0, 0], solo contribuye x = 1. El espectro en orden
natural es [1, −i, −1, i]. En u = 1 se obtiene cos(−π/2) + i sen(−π/2)
= −i. Las cuatro magnitudes valen uno. En la inversa para x = 1 los
cuatro productos valen uno y 4/4 recupera la muestra. Cambiar la posición
de ese impulso modifica la fase y preserva las magnitudes.

Otra comprobación consiste en una imagen constante de 3 × 5 con valor 9.
La continua vale 135 y los demás coeficientes son cero salvo error de cálculo.
En una entrada real el coeficiente en (−u mod W, −v mod H) es el conjugado
del de (u,v). La [prueba de Parseval](../tests/test_fourier.py) comprueba
que Σ |f|² = Σ |F|² / (HW).

## De los complejos a la pantalla

- **Posición.** El motor conserva F[0,0] en la esquina. El centrado desplaza
  circularmente cada eje N en ⌊N/2⌋. La lectura en ciclos por eje usa
  frecuencias con signo y representa Nyquist par como −N/2.
- **Magnitud.** Si A = |F| y M es el máximo de A, se representa
  255 A/M o 255 log(1 + A)/log(1 + M). Si M = 0, toda la vista es negra.
- **Fase.** Se obtiene con atan2(Im F, Re F) en [−π, π] y se representa de
  negro a blanco. Si A ≤ 10⁻¹² M se muestra 128 y se indica fase indefinida.
  El coeficiente original permanece intacto.
- **Reconstrucción.** Se mide el error complejo e = g − f antes de redondear.
  El panel indica máx |e| y RMSE = √(Σ |e|² / (HW)). Para mostrar la inversa
  se toma la parte real, se satura a [0,255] y se redondean los medios hacia
  arriba. Los tiempos incluyen solo las transformadas directas.

La ventana procesa hasta 512 muestras por eje. Si la imagen excede ese
límite, muestra las dimensiones del recorte centrado. No se interpola ni se
añaden ceros. Con un sobrante impar se deja una muestra adicional a la
derecha o abajo. La selección y las ecuaciones usan coordenadas del recorte.
En imágenes con dimensiones incompatibles con la FFT, selecciona una región
compatible o usa la DFT sobre la región actual.

La [validación](validacion.md) reproduce el cálculo con una referencia
sintética o local. Las pruebas cubren el [espectro](../tests/test_spectrum.py),
el [desglose](../tests/test_fourier_detail.py) y la [ventana](../tests/test_fourier_window.py).
