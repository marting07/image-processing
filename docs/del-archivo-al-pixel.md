# Práctica 1 · Del archivo al píxel

La práctica corresponde a la unidad 1 de [Visión Computacional I](temario.md).
Su objetivo es comprobar cómo se representa una imagen en memoria y seguir
un píxel al cambiar de canal, de escala y de posición en la ventana.

## 1. Reconocer un píxel RGB

1. Ejecuta `python -m image_processing`. Verás Lena si tienes la muestra local o **Ondas RGB** en su ausencia.
2. Elige **Generar patrón → Barras RGB** y usa 9 píxeles de ancho y 2 de alto.
3. Introduce X = 0 e Y = 1 en el inspector. Comprueba que el original sea
   `#FF0000` y que los valores de rojo, verde y azul sean 255, 0 y 0.
4. Elige **Rojo**. En **Color** aparece rojo puro. Al pulsar **Intensidad**,
   ese mismo píxel se ve blanco porque su componente roja es 255. En los
   canales **Verde** y **Azul** se ve negro porque ambas componentes valen 0.
5. Pulsa **Gris** para calcular el promedio de los tres canales. Vuelve a
   **Original** para comprobar que los colores de la imagen siguen intactos.

Las coordenadas parten de cero. La altura es el número de filas y la anchura,
el de columnas. Por tanto, el píxel seleccionado se consulta en `imagen[1, 0]`.
El original RGB tiene forma `(2, 9, 3)`. Cada canal y la vista gris tienen forma
`(2, 9)`.

## 2. Comprobar el promedio

Con la definición de promedio aritmético de esta práctica, las tres barras
saturadas dan el mismo gris. Cada una tiene un único canal de valor 255.

| Vista en (0, 1) | Operación | Resultado |
| --- | --- | --- |
| Rojo | Leer el canal 0 | 255 |
| Verde | Leer el canal 1 | 0 |
| Azul | Leer el canal 2 | 0 |
| Gris | (255 + 0 + 0) / 3 | 85 |

[La implementación](../image_processing/operations/color.py) convierte las
muestras a enteros de Python antes de sumar y calcula `(R + G + B + 1) // 3`.
Sumar uno antes de dividir por tres permite redondear al entero más cercano.
Para un blanco, la suma intermedia es 765 y el resultado sigue siendo 255.
La [prueba de color](../tests/test_color.py) incluye esos valores y los dos
posibles residuos distintos de cero.

El inspector mantiene la muestra del original. La tabla de 5 × 5 muestra los
valores del canal visible, o el promedio cuando se ve el original RGB. Las
celdas fuera de la imagen se marcan con un guion. El centro está resaltado.

## 3. Comparar los canales y recomponer la imagen

Con Lena puedes comparar los canales en cualquier píxel. Para reproducir los valores exactos de la tabla, genera **Ondas RGB** con tamaño 640 × 448. Selecciona **Comparar RGB** e
introduce X = 320 e Y = 224. Los cuatro paneles comparten el marcador, el
zoom y el desplazamiento. Prueba a ampliar desde el panel verde y a mover
el marcador desde el azul.

| Panel | Color | Intensidad |
| --- | --- | --- |
| R | (217, 0, 0) | (217, 217, 217) |
| G | (0, 238, 0) | (238, 238, 238) |
| B | (0, 0, 174) | (174, 174, 174) |
| Recomposición | (217, 238, 174) | (217, 238, 174) |

La intensidad de un canal es el valor de su propia matriz. El promedio de
los tres da 210 en esta posición. La matriz local de la comparación muestra
ese promedio. Para explorar la matriz de un solo canal, pulsa su nombre.

La recomposición crea otra matriz. En cada posición se cumple
`RGB[y, x] = (R[y, x], G[y, x], B[y, x])`. El selector solo modifica cómo
se dibujan los tres primeros paneles. La [prueba de recomposición](../tests/test_window.py)
compara la imagen reconstruida con la original muestra por muestra.

La vista inicial de cada canal usa **Color**. El laboratorio recuerda tu
elección al cambiar de canal durante la sesión. Los controles RGB quedan
desactivados cuando la imagen de entrada ya es una matriz de grises.

## 4. Probar los patrones y el zoom

| Patrón | Qué comprobar |
| --- | --- |
| Impulso | En 5 × 5 solo la posición central tiene valor 180. |
| Rampa | Con ancho 5 cada fila vale 0, 64, 128, 191 y 255. |
| Tablero | Las casillas alternan entre 0 y 255 desde el negro superior izquierdo. |
| Barras RGB | El canal activo cambia en los tercios del ancho. |
| Ondas RGB | Una función periódica de la posición recorre una paleta interpolada. |

Cada lado de un patrón admite de 1 a 1024 píxeles. Pulsa **1:1** para volver
a la escala unitaria o **Ajustar** para ver la imagen completa. La rueda cambia
la escala alrededor del cursor. Arrastra para desplazar la imagen. Comprueba
que la matriz conserva sus valores al ampliar. En una vista reducida, utiliza
las coordenadas del inspector para seleccionar cualquier muestra concreta.

## 5. Abrir una imagen propia

Elige **Abrir imagen** o ejecuta `python -m image_processing /ruta/imagen.png`.
Para imágenes RGB en texto, sigue la [práctica de PPM P3](representacion.md).
La lectura también admite PNG y JPEG estáticos de 8 bits en gris o RGB, sin canal alfa,
hasta 16 millones de píxeles. Si la cámara guardó un giro en los
datos EXIF, la foto se endereza al abrirla y las coordenadas corresponden a esa matriz. El lector comprueba el formato, las dimensiones
y el cierre de archivo. La recuperación de datos JPEG dañados depende del
decodificador de Qt. Si el archivo se rechaza, la sesión anterior sigue activa.

La lectura y las operaciones costosas se ejecutan en un proceso local. Cuando
se pide otra vista, solo se presenta la respuesta vigente. El cambio de canal
parte del original. Para encadenar brillo y negativo, abre
[Experimentos](experimentos.md).
