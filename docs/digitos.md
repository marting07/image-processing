# Etapa 20A · Dígitos manuscritos

Abre **Lena → Visión II → Dígitos manuscritos** (Ctrl+Shift+N) y elige **Dígitos de prueba**. Son dígitos
reales escritos por personas. ¿Hasta dónde llegan los métodos de la [etapa 19](figuras.md) si solo ven 64
números?

Las figuras de la 19 se describían con medidas elegidas a mano. Aquí se comparan directamente los píxeles.

## Entregas de la etapa

| Entrega | Tema | Estado |
| --- | --- | --- |
| 20A | Centros y vecinos más cercanos | Completa |
| 20B | [Perceptrón multicapa](perceptron.md) con gradientes a mano | Completa |
| 20C | [Red convolucional pequeña](convolucional.md) | Completa |

## Cinco experimentos

Deja 1000 muestras de entrenamiento y la prueba sin desplazar.

1. **Centros o vecinos.** Los vecinos aciertan 95,9 % y el centro más cercano, 89,1 %. Cambia **Ver** y
   busca los fondos rojos.
2. **Un centro no basta.** Con centros solo se reconoce el 64 % de los unos. Unos se escriben como un palo y
   otros con base o con bandera. Su media se parece poco a cualquiera de ellos.
3. **Más muestras.** Los vecinos aciertan 82,1 % con 100 muestras, 91,4 % con 300 y 98,1 % con 3000. Los
   centros se quedan en 89,4 % aunque reciban 3000.
4. **Una columna.** Desplaza la prueba una columna. Los vecinos bajan a 58,5 % y los centros a 33,4 %. Para
   estos métodos cada píxel es una medida distinta y no saben que son vecinos entre sí. La
   [20B](perceptron.md) lo reduce con muestras desplazadas y la [20C](convolucional.md), con la
   forma de la red.
5. **Tu letra.** Pulsa **Dibujar…** y escribe varios dígitos separados. Selecciona uno para ver las muestras que
   votaron. Con 3000 muestras hay más estilos con los que comparar.

## Los datos

El conjunto [*Optical Recognition of Handwritten Digits*](../image_processing/data/README.md) de UCI tiene 5620
dígitos con licencia CC BY 4.0. Cada uno partió de un mapa binario de 32 × 32, dividido en bloques de 4 × 4. El
valor de cada bloque es su número de píxeles con tinta, de 0 a 16.

| Parte | Dígitos | Uso |
| --- | --- | --- |
| Entrenamiento | Los primeros 3000 de 30 personas | Muestras y centros |
| Validación | Los 823 siguientes | Elegir el número de vecinos |
| Prueba | 1797 de otras 13 personas | Medir |

La prueba mide si el método entiende la letra de personas nuevas. La validación puede tener letra de las
mismas personas que el entrenamiento, porque el archivo no las identifica. Por eso suele dar un poco más.

## Método

Los 64 valores usan la misma escala, así que se comparan sin dividir entre su desviación. El
[buscador](../image_processing/operations/nearest_class.py) usa

```text
|a − b|² = |a|² + |b|² − 2 a·b
```

Los tamaños |b|² se calculan una vez y cada comparación solo necesita un producto. Con enteros el resultado es
exacto. Cada dígito se compara con todas las muestras, así que el tiempo crece con ellas.

El número de vecinos se elige entre 1, 3, 5, 7 y 9 en validación. Con el mismo acierto se prefieren menos.
Los empates de votos se resuelven por la menor distancia media, como en la [19B](desconocidas.md).

## Tus propias imágenes

Con **Imagen** o **Dibujar…** se separan las regiones como en la 19A y se leen de izquierda a derecha.
[Cada región](../image_processing/operations/digit_grid.py) se ajusta a 32 filas y conserva su proporción
entre 8 y 24 columnas, se centra y se cuenta por bloques. UCI usó programas de NIST para ese paso, así que el resultado se
parece pero no es idéntico.

## Caso comprobable a mano

**Una barra de 4 × 16 píxeles.** Se amplía a 8 × 32. Ocupa las columnas 12 a 19 del mapa y llena los bloques
cuarto y quinto. Las ocho filas valen 0, 0, 0, 16, 16, 0, 0, 0.

**Tres muestras.** Con (0, 0), (3, 4) y (1, 0), el punto (0, 1) está a

- 0 + 1 − 0 = 1,
- 25 + 1 − 8 = 18,
- 1 + 1 − 0 = 2.

El orden es la primera, la tercera y la segunda.

La [prueba](../tests/test_digit_recognition.py) comprueba los dos casos y compara la búsqueda con la suma
directa.

## Límites

- Toda región completa recibe un dígito, aunque sea una letra o una mancha.
- Un dígito partido en dos trazos cuenta como dos. Dos dígitos que se tocan cuentan como uno.
- Un dibujo con el ratón no se parece del todo a la letra a lápiz del conjunto. El acierto en la prueba no
  vale para tus dibujos ni para fotografías.
- La hoja muestra los primeros 512 dígitos de prueba. Los porcentajes y la matriz usan los 1797.

```sh
python -B -m unittest discover -s tests -p 'test_digit_recognition*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
