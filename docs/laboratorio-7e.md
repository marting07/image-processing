# Etapa 7E · Imágenes integrales y sumas rectangulares

Abre **Ondas RGB** o la [copia local de Lena](../README.md) y pulsa
**Integral** (Ctrl+I). El propósito de la práctica es comparar la suma
de todos los píxeles seleccionados con cuatro lecturas de una tabla.
La [derivación de 4.7](prefijos-7e.md#derivacion) explica cómo construirla
y por qué se vuelve a sumar la intersección.

## Leer los cuatro mapas

El origen (0, 0) está arriba a la izquierda. Las coordenadas se indican
como (x, y) y la tabla se lee en orden de fila y columna, H[y, x].
Usa la rueda para acercarte, arrastra para desplazarte y pulsa **Ajustar**
para recuperar el encuadre. Los cuatro mapas comparten la vista.

| Mapa | Qué muestra | Escala |
| --- | --- | --- |
| Entrada gris | Región seleccionada y contribución de cada prefijo | Intensidad original o promedio RGB redondeado |
| Prefijos H | Suma desde (0, 0) hasta cada píxel, ambos incluidos | El último prefijo corresponde a blanco si es positivo |
| Suma | Convolución con una caja de unos centrada en cada píxel | La suma máxima corresponde a blanco si es positiva |
| Media | Suma dividida entre el área válida de la caja | Intensidades de 0 a 255, medios hacia arriba |

El radio horizontal y el vertical determinan el tamaño nominal
$(2r_x+1)\times(2r_y+1)$. Al cambiar los radios o la escena, pulsa
**Calcular**. El área válida cuenta solo los píxeles dentro de la imagen.
Con extensión de ceros, la suma es la misma que al recortar la ventana.
Dividir entre el área válida conserva una constante incluso en las esquinas.

La tabla y las sumas de caja se guardan en enteros de 64 bits. Las
vistas de prefijos y sumas usan máximos independientes y redondean
$255v/\mathrm{máximo}$ al entero más próximo. Con máximo cero quedan
en negro. El inspector lee los enteros originales. Solo la media se
cuantiza para volver a usarla como imagen gris.

## Cuatro lecturas

1. En **Caja centrada**, pulsa sobre un píxel de cualquiera de los mapas
   o escribe X e Y. Con radios 15 y 10 en (256, 256) de una imagen de
   512 × 512, la selección mide 31 × 21 y abarca 651 muestras. En (0, 0)
   solo caben 16 × 11. Comprueba la diferencia cero en ambos casos.
2. En **Dos esquinas**, selecciona (320, 330) y (202, 229) en cualquier
   orden. El contorno abarca 119 × 102 = 12 138 píxeles. Se reutiliza la
   tabla. Las vistas inferiores conservan los radios del último cálculo.
3. Bajo **Cuatro lecturas**, elige **A**, **B**, **C** o **D**. La entrada
   resalta en turquesa los prefijos que se suman y en naranja los que se
   restan. A llega hasta la esquina inferior derecha. B termina una fila
   antes del inicio de la región. C termina una columna antes. D recupera
   la parte común de B y C. Un prefijo que acaba antes del origen vale cero.
4. Marca el mismo píxel dos veces. Para este rectángulo de área uno,
   $A-B-C+D$ debe devolver la intensidad gris. En **Toda la imagen**,
   B, C y D son cero y A contiene la suma completa.
5. Con Lena, compara el promedio de una región del sombrero con otra del
   fondo. Prueba radios (1, 1) y (15, 10) para observar cómo se pierde
   detalle al ampliar la ventana.

La consulta de la tabla requiere cuatro lecturas con cualquier área.
El inspector también recorre la región seleccionada para comprobar el
resultado. Esta comprobación cuesta tiempo proporcional al área y solo
se efectúa sobre la selección, fuera del cálculo del mapa de cajas.

## Ejemplo de Calderón

Elige **Ejemplo 4.7.1** y pulsa **Calcular**. Los radios vuelven a 1.
La entrada de cinco filas y siete columnas contiene unos. Los números
sobre las celdas son los valores de las matrices. Se ven a partir de
24 píxeles por celda. Contrasta las [dos tablas de las páginas 72 y 73](prefijos-7e.md#ejemplo).

| Centro | A − B − C + D | Suma directa | Media |
| --- | --- | ---: | ---: |
| (3, 2) | 20 − 5 − 8 + 2 | 9 | 1 |
| (3, 0) | 10 − 0 − 4 + 0 | 6 | 1 |
| (0, 0) | 4 − 0 − 0 + 0 | 4 | 1 |

En **Toda la imagen** se recupera el último prefijo, 35. El ejemplo
distingue la convolución de caja sin normalizar de la media de caja.

## Repetir las comprobaciones

Desde la raíz del proyecto con el entorno activado, ejecuta las pruebas
de la etapa y el recorrido del laboratorio con datos sintéticos.

```sh
python -B -m unittest discover -s tests -p 'test_integral*.py' -v
python -B -m validation.reference
```

El recorrido comprueba las esquinas, la selección de 12 138 píxeles y
los 35 valores de cada matriz del ejemplo sin tolerancia de redondeo.
Para repetirlo con la referencia privada de 512 × 512, usa
`python -B -m validation.reference --lena`. Mantén las capturas y
resultados de esa imagen fuera del repositorio.

En **Experimentos**, **Integral** lee la entrada activa. Solo **Usar
media como entrada** promueve la imagen completa de medias correspondiente
a los radios elegidos. Una selección libre sirve para consultar sumas.
Se conservan el original y el resultado anterior al volver sin promover.
El ejemplo y los recortes centrales de imágenes mayores de 512 píxeles
en algún eje solo admiten inspección. Los bordes y las coordenadas se
refieren al área analizada.
