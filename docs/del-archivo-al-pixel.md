# Práctica 1 · Del archivo al píxel

La práctica corresponde a la unidad 1 de [Visión Computacional I](temario.md).
Su objetivo es comprobar cómo se representa una imagen en memoria y seguir
un píxel al cambiar de canal, de escala y de posición en la ventana.

## 1. Reconocer un píxel RGB

1. Ejecuta `python -m image_processing`. Verás el patrón sintético **Ondas RGB**.
2. Elige **Generar patrón → Barras RGB** y usa 9 píxeles de ancho y 2 de alto.
3. Introduce X = 0 e Y = 1 en el inspector. Comprueba que el original sea
   `#FF0000` y que los valores de rojo, verde y azul sean 255, 0 y 0.
4. Alterna **Rojo**, **Verde**, **Azul** y **Gris**. Un canal se representa
   como intensidad de gris. El marcador conserva las mismas coordenadas.
   Vuelve a **Original** para ver los tres canales en color.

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

## 3. Probar los patrones y el zoom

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

## 4. Abrir una imagen propia

Elige **Abrir imagen** o ejecuta `python -m image_processing /ruta/imagen.png`.
La lectura admite PNG y JPEG estáticos de 8 bits en gris o RGB, sin canal alfa,
hasta 16 millones de píxeles. Se usan las coordenadas de la matriz decodificada
sin aplicar rotaciones EXIF. El lector comprueba el formato, las dimensiones
y el cierre de archivo. La recuperación de datos JPEG dañados depende del
decodificador de Qt. Si el archivo se rechaza, la sesión anterior sigue activa.

La lectura y las operaciones costosas se ejecutan en un proceso local. Cuando
se pide otra vista, solo se presenta la respuesta vigente. El cambio de canal
parte del original. El encadenamiento explícito de resultados se incorporará
en la etapa 2.
