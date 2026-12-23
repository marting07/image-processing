# Etapa 5 · Geometría

Continúa en la [práctica 5B](geometria-5b.md) para comparar recorridos, explorar coordenadas log-polares y estimar H a partir de puntos.

¿Cómo se obtiene el color de un píxel después de una rotación? Sigue un
punto de Lena desde el destino hasta las muestras de la entrada. La práctica
cubre las transformaciones afines, la interpolación y la aplicación de una
homografía de la sección 1.3 de los [apuntes de Félix Calderón](temario.md).

## Girar y seguir un píxel

1. Abre la [muestra local de Lena](../README.md) y entra en **Experimentos → Geometría**.
2. Elige **Rotación**, **25°** y **Bilineal**. Pulsa **Aplicar**. La salida
   conserva el tamaño de la entrada. Las esquinas negras corresponden a
   posiciones que no tienen una muestra de origen válida.
3. Haz clic en la salida. El marcador izquierdo señala el origen continuo
   que corresponde al píxel seleccionado. El panel derecho indica el índice
   de la matriz como `[fila, columna]`. Si haces clic en la entrada, el
   laboratorio busca el destino visible más cercano y vuelve a calcular su
   origen. El redondeo puede desplazar ligeramente el marcador.
4. Pulsa **Ver cálculo**. Examina la inversa, los índices de los vecinos,
   sus pesos y el aporte de cada uno. Cambia a **Vecino más cercano**,
   vuelve a aplicar y compara el borde del sombrero al ampliar la imagen.
5. Prueba **Identidad** con los dos métodos. La última fila y la última
   columna también deben conservarse. **Histogramas** permite revisar los
   conteos. Los píxeles de fondo cuentan en el nivel cero.

## Del destino al origen

Las coordenadas representan centros de píxel. La esquina superior izquierda
es (0, 0). La columna x aumenta a la derecha y la fila y hacia abajo.
La matriz directa H transforma la entrada en salida. Para cubrir todos los
centros del destino, el algoritmo recorre la salida y evalúa la inversa.

```text
(a, b, w)ᵀ = H⁻¹ · (x, y, 1)ᵀ
(u, v) = (a / w, b / w)
```

Si w es nulo o numéricamente inestable se asigna negro. También se asigna
negro si el origen queda fuera de `[0, ancho − 1] × [0, alto − 1]`, salvo
una tolerancia de 10⁻⁹ píxeles en los límites. El borde se comprueba antes
de redondear. La vista previa espacia los destinos y consulta la entrada
completa. **Aplicar** evalúa todos los destinos.

### Ejemplo de interpolación

Para el punto (0.25, 0.5) en la matriz gris `[[0, 10], [20, 30]]`, el
vecino más cercano es (0, 1) y su valor es 20. Un empate en un eje favorece
el índice mayor.

En bilineal, sean α y β las partes fraccionarias de u y v. Los pesos de
izquierda a derecha son `(1−α)(1−β)` y `α(1−β)` en la fila superior,
y `(1−α)β` y `αβ` en la inferior.

| Índice [y, x] | Valor | Peso | Aporte |
| --- | ---: | ---: | ---: |
| [0, 0] | 0 | 0.375 | 0 |
| [0, 1] | 10 | 0.125 | 1.25 |
| [1, 0] | 20 | 0.375 | 7.5 |
| [1, 1] | 30 | 0.125 | 3.75 |

La suma da 12.5 y se redondea una sola vez a **13**. El cálculo se repite
por canal en RGB. En el último centro de una fila o columna el vecino
siguiente tiene peso cero y reutiliza el último índice válido.

### Empates con escalas decimales

En la fila `[0, 3, 6, 9, 12, 15, 18]`, una ampliación del 120 % alrededor
de la columna 3 lleva el destino 0 al origen `3 − 3 / 1.2 = 0.5`.
El vecino más cercano elige la columna 1 y devuelve **3**. La bilineal
promedia 0 y 3 y devuelve **2**. La representación binaria de la inversa
puede dejar la coordenada ligeramente por debajo de 0.5.

El motor y **Ver cálculo** comparten el desempate. Para una cantidad z,
con k = ⌊z⌋, eligen k + 1 si `z − k ≥ 0.5 − ε` y k en otro caso.
Se usa ε = 10⁻¹² píxeles al elegir índices y 10⁻⁹ niveles al cuantizar la
suma bilineal, porque el contraste entre vecinos amplifica el error.
Los pesos mantienen su precisión hasta el final. Las [pruebas de regresión](../tests/test_validation.py)
incluyen una transición de 0 a 255 y valores a ambos lados del empate.

## Componer una transformación afín

Elige **Matriz 3 × 3…**. La parte superior muestra la matriz directa editable
y su inversa. El formulario inferior construye una matriz nueva. Para
comparar una composición con los pasos separados, prueba escala X de 0.76,
escala Y de 0.86, giro de −15°, cizalla X de 12° y traslación X de 30 píxeles.
Pulsa **Generar matriz → Usar matriz → Aplicar**.

La matriz usa vectores columna. Si el pivote es el centro,
`c = ((ancho − 1)/2, (alto − 1)/2)`. También puedes elegir el origen.
El giro positivo es horario en coordenadas de imagen.

```text
H = T(tx, ty) · T(c) · R · S · C · T(−c)

C = [ 1         tan(cx) ]    S = [ sx  0  ]    R = [ cos(θ)  −sin(θ) ]
    [ tan(cy)   1       ]        [ 0   sy ]        [ sin(θ)   cos(θ) ]
```

Los bloques lineales se completan en coordenadas homogéneas con una tercera
fila y columna de identidad. T añade la traslación en la última columna.
Los ángulos se introducen en grados. El acceso rápido **Escala** expresa
porcentajes y el editor usa factores, de modo que 80 % equivale a 0.8.
Componer antes de aplicar evita redondear entre operaciones. **Usar
resultado como entrada** permite estudiar el efecto de remuestrear varias
veces. Una escala nula produce una matriz singular. El editor explica el
problema y bloquea la confirmación hasta corregirlo.

## Proyección de Lena · Figura 1.20

Elige **Proyectiva** y deja el control en **10 × 10⁻⁴**. El ejemplo de
la sección 1.3.5 evalúa el mapa de salida a entrada. Con p = 0.001,
`(u, v) = (x, y) / (1 + p x)`. Por ejemplo, el destino (250, 0) consulta
el origen (200, 0). Al abrir el editor verás el signo opuesto en la
matriz directa.

```text
    [  1      0  0 ]            [ 1      0  0 ]
H = [  0      1  0 ]     H⁻¹ = [ 0      1  0 ]
    [ −0.001  0  1 ]            [ 0.001  0  1 ]
```

Puedes editar los nueve coeficientes para aplicar otra homografía conocida.
La estimación a partir de correspondencias queda para una práctica posterior.

## Pruebas reproducibles

Las pruebas de [matrices](../tests/test_matrix.py) y [remuestreo](../tests/test_geometry.py)
cubren composición, singularidad, identidad, interpolación, bordes y división
homogénea. Las pruebas del [editor](../tests/test_matrix_editor.py) y de la
[ventana](../tests/test_geometry_window.py) ejercitan la precisión, la selección,
la cancelación, el encadenamiento y el ejemplo de 12.5. Usan matrices sintéticas.
