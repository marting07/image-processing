# Etapa 14B · Bordes con supresión e histéresis

Abre **Lena → Visión II → Puntos y líneas → Bordes 14B…** y pulsa sobre un
trazo. La gráfica muestra cómo sube y baja la magnitud al cruzarlo. ¿En qué píxel está el borde?

Un umbral sobre la magnitud da bandas gruesas y obliga a elegir entre ruido y
huecos. Aquí se resuelven por separado. Primero se busca el máximo a través del
borde y después se decide con dos umbrales. Es el esquema de
[Canny (1986)](https://doi.org/10.1109/TPAMI.1986.4767851). El mapa resultante
es la entrada de las [rectas de 14C](rectas.md)
y los [círculos de 14D](circulos.md).

Los apuntes de Calderón no incluyen este método. La etapa pertenece a la
[unidad 1 de Visión II](temario.md#visión-computacional-ii) y parte de las
[derivadas de 7D](laboratorio-7d.md).

## Cuatro experimentos

Elige **Contornos conocidos**. Es la escena de [14A](puntos.md), con su contorno
exacto. Se mide qué parte del contorno queda cubierta y cuántos píxeles sobran.

1. **Adelgazar.** Con los valores iniciales, 2439 píxeles superan el umbral alto.
   Tras la supresión quedan 1025 en cuatro trazos, uno por figura. Cubren todo el
   contorno, sin sobrantes y a 0,39 px de media.
2. **Dos umbrales.** Pon **Ruido σ** en 20, **σ** en 1,5 y **Umbral alto** en 20. Con
   **Bajo / alto** al 100 % solo hay un umbral. El contorno se parte en 61 trazos y
   se cubre el 76,2 %. Al 40 % se recuperan 363 píxeles débiles, quedan cuatro
   trazos y la cobertura sube al 99,9 %, sin sobrantes.
3. **Cuando la histéresis falla.** Cambia **σ** a 1 y **Umbral alto** a 12. Ahora el
   ruido supera el umbral alto en muchos sitios y arrastra a sus vecinos. Sobran
   11 548 píxeles al 40 % y 736 al 100 %. Vuelve a σ = 1,5 y no sobra ninguno.
4. **Sobel.** Pon **Ruido σ** en 10, **Umbral alto** en 12 y **Bajo / alto** en 40 %.
   Sobel deja 14 577 sobrantes y la derivada de gaussiana con σ = 1, ninguno.
   Sobel suaviza solo con tres muestras.

## Los tres pasos

### 1. Gradiente

La derivada de gaussiana suaviza y deriva en una sola convolución. Sobel usa los
pesos (1, 2, 1)/4 en un eje y la diferencia central en el otro. Es la máscara
habitual dividida entre ocho. Con esta escala ambos operadores dan la pendiente
exacta de una rampa y comparten las unidades del umbral, niveles por píxel.

### 2. Supresión de no máximos

Sea el gradiente (gx, gy) con |gx| ≥ |gy|. Su recta corta la columna vecina entre
dos centros, a distancia t = |gy|/|gx| del más próximo. Se interpola la magnitud.

```text
m₊ = (1 − t) m(x + 1, y) + t m(x + 1, y ± 1)       ± según el signo de gy/gx
m₋ = (1 − t) m(x − 1, y) + t m(x − 1, y ∓ 1)
```

Si |gy| > |gx| se intercambian los ejes. El píxel se conserva si m > m₋ y m ≥ m₊.
La desigualdad estricta en un solo lado resuelve los empates.

### 3. Histéresis

| Magnitud del máximo | Decisión |
| --- | --- |
| m ≥ alto | Fuerte. Se acepta |
| bajo ≤ m < alto | Débil. Se acepta si está unido a uno fuerte |
| m < bajo | Se descarta |

La unión usa ocho vecinos y puede pasar por otros píxeles débiles. El
[motor](../image_processing/operations/edges.py) la resuelve con las
[regiones conectadas de 13A](segmentacion.md#agrupar-los-píxeles).

## Caso comprobable a mano

Toma una imagen con filas iguales, 20 20 20 120 120 120. Con Sobel, gy = 0 y la
magnitud de cada fila es 0 0 50 50 0 0. El borde está entre las columnas 2 y 3, y
ambas empatan. Se conserva la 2, porque 50 > 0 y 50 ≥ 50. En la 3 falla 50 > 50.

Para la histéresis, toma los máximos 5 5 12 5 0 5 5 con bajo 4 y alto 10. El 12 es
fuerte y acepta los tres cincos que lo tocan en cadena. El cero corta el paso y los
dos últimos se descartan. La [prueba](../tests/test_edges.py) comprueba ambos casos.

## Medir el contorno

- **Cobertura.** Se recorre el contorno continuo con 950 muestras, a un píxel o
  menos entre sí. Una muestra está cubierta si hay un borde a 1,5 px o menos.
- **Precisión.** Fracción de los bordes detectados a 1,5 px o menos del contorno.
- **Distancia media.** Solo cuenta los aciertos. Las rectas del rectángulo y la L
  pasan entre píxeles, de modo que su error mínimo es 0,5 px.

## Límites y encadenamiento

- La posición es entera, sin ajuste subpíxel.
- En las esquinas la dirección cambia deprisa. Al suavizar más, el trazo las
  recorta. Sin ruido, umbral alto 8 y σ = 2,5 la cobertura baja al 98,5 %.
- Los umbrales son absolutos. Hay que ajustarlos al contraste de cada imagen.
- En el marco de un píxel de la imagen no se buscan máximos.
- Si un eje supera 512 píxeles se analiza lo que indique el [encuadre](fotografias.md#encuadre), sin encadenar.

Desde **Experimentos**, **Usar bordes como entrada** encadena la máscara de 0 y 255.
**Volver** regresa a Puntos sin cambiar su resultado.

```sh
python -B -m unittest discover -s tests -p 'test_edges*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
