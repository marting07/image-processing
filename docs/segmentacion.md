# Etapa 13 · Segmentación por umbral y regiones

Abre **Lena → Segmentar** (Ctrl+G) o genera **Ondas RGB** de 512 × 512.
El laboratorio elige un umbral, separa los píxeles en dos clases y agrupa
los que se tocan. Pulsa una región para ver su área, su caja y su centroide.
¿Corresponde cada color a un objeto de la escena?

Segmentar es asignar cada píxel a una región. La intensidad por sí sola no
sabe qué es un objeto. Esta práctica mide cuándo basta y cuándo falla.

## Entregas de la etapa

| Entrega | Contenido | Estado |
| --- | --- | --- |
| 13A · Umbral y regiones | Otsu, regiones conectadas, área mínima e intersección sobre unión | Esta práctica |
| 13B · Crecimiento de regiones | Partir de semillas elegidas en la imagen y crecer por semejanza local | [Práctica con semillas](crecimiento-regiones.md) |

Los apuntes de Calderón no incluyen un apartado de segmentación. La etapa
responde a la unidad 6 de Visión I del [temario](temario.md). Los métodos por
[varios modos del histograma](clases-histograma.md) y por grafos corresponden a Visión II.

## Tres experimentos

Cambia **Imagen** por **Figuras conocidas**. La escena de 256 × 256 tiene un
disco, un rectángulo, un anillo y dos cuadrados que comparten una esquina. El
fondo vale 80 y los objetos 160. Su máscara se conoce y permite medir el acierto.

1. **Vecinos.** Pon **Ruido σ** en 0. Se recuperan los 12 849 píxeles con
   IoU = 1. Con 8 vecinos hay cuatro regiones. Con 4 vecinos hay cinco,
   porque los cuadrados solo se tocan en diagonal.
2. **Ruido y área mínima.** Con σ = 20, T = 118 y 8 vecinos aparecen 1375
   regiones. Compara **Área mínima** 1 y 30. El IoU pasa de 0,8739 a 0,9798 y
   quedan las cuatro figuras. Con 2500 se pierden también los cuadrados.
   El área mínima quita motas del fondo, pero no rellena los huecos.
3. **Luz desigual.** Pon σ = 0 y **Luz** en 100. El fondo derecho alcanza 130 y
   supera al borde izquierdo del disco, que baja a 122. Otsu elige T = 99 y el IoU cae
   a 0,4290. Pasa a **Manual** y busca un valor mejor. Con T = 130 se llega a
   0,8249, el máximo entre los valores pares de 90 a 180. Ningún umbral único
   recupera la máscara, aunque cada figura se distinga a simple vista.
   Pulsa **Semillas 13B…** para resolver la misma escena con
   [crecimiento de regiones](crecimiento-regiones.md).

En **Comparación con la máscara conocida**, el blanco es acierto, el naranja
sobra y el azul falta.

## Elegir el umbral con Otsu

Para cada T, los píxeles con v < T forman la clase 0 y los de v ≥ T la clase 1,
igual que en el [umbral de la etapa 3](intensidad.md). Sean n₀ y n₁ sus conteos,
N = n₀ + n₁ y S₀ y S las sumas de intensidad de la clase 0 y del total.
[Otsu (1979)](https://doi.org/10.1109/TSMC.1979.4310076) elige el T que maximiza
la varianza entre clases.

```text
σ_B²(T) = (n₀/N)(n₁/N)(μ₁ − μ₀)² = (N S₀ − n₀ S)² / (N² n₀ n₁)
σ² = σ_W² + σ_B²                   η = σ_B² / σ²
```

La varianza total σ² no depende de T. Por eso maximizar σ_B² equivale a
minimizar la varianza dentro de las clases, σ_W². La separabilidad η va de 0 a 1.

El [motor](../image_processing/operations/otsu.py) usa los conteos del
[histograma](../image_processing/operations/histogram.py) y compara las
fracciones con enteros, sin redondeo. Los niveles vacíos entre dos grupos dan
la misma partición y empatan. Se toma el centro del empate, ⌊(primero + último + 1)/2⌋.
Una imagen de un solo nivel no tiene dos clases y Otsu lo indica.

La curva naranja muestra σ_B² escalada a su máximo. La línea verde señala T.
En **Manual** se lee qué porcentaje del máximo alcanza el umbral elegido.

### Caso comprobable a mano

Toma seis píxeles, 10, 10, 20, 90, 100 y 100. Entonces N = 6 y S = 330.

| T | n₀ | S₀ | (N S₀ − n₀ S)² / (N² n₀ n₁) |
| --- | ---: | ---: | ---: |
| 11 a 20 | 2 | 20 | 1012,5 |
| 21 a 90 | 3 | 40 | 1736,11 |
| 91 a 100 | 4 | 130 | 1012,5 |

El máximo empata de 21 a 90 y T = ⌊112/2⌋ = 56. Las medias son 13,33 y 96,67.
La varianza total es 1758,33 y η = 0,987. La [prueba](../tests/test_otsu.py)
comprueba estos valores y contrasta otros doce histogramas con la definición.

## Agrupar los píxeles

El [motor de regiones](../image_processing/operations/components.py) recorre la
máscara por filas dos veces, como en el método secuencial de
[Rosenfeld y Pfaltz (1966)](https://doi.org/10.1145/321356.321357).

1. Cada blanco mira a sus vecinos ya visitados, dos con conectividad 4 y cuatro
   con conectividad 8. Copia la etiqueta menor o crea una nueva. Si dos
   etiquetas se encuentran, anota que son equivalentes.
2. El segundo recorrido cambia cada etiqueta por la de su grupo, numera las
   regiones según su primer píxel y acumula área, caja y centroide.

```text
#.#.#      1 . 2 . 3      1 . 1 . 1
#.#.#  →   1 . 2 . 3  →   1 . 1 . 1
#.###      1 . 2 2 2      1 . 1 1 1
###..      1 1 1 . .      1 1 1 . .
```

En la tercera fila 3 se une a 2 y en la cuarta 2 se une a 1. La
[prueba](../tests/test_components.py) sigue este caso y compara máscaras
aleatorias con una inundación independiente.

La caja incluye ambos extremos. El centroide promedia las coordenadas de los
centros de los píxeles y puede quedar fuera de la región, como en el anillo.

## Medir el acierto

La intersección sobre unión divide los píxeles comunes a ambas máscaras entre
los que pertenecen al menos a una.

```text
IoU = comunes / (comunes + sobrantes + faltantes)
```

Con `###.` estimada y `.###` esperada hay 2 comunes, 1 sobrante y 1 faltante,
de modo que [IoU = 2/4](../image_processing/operations/overlap.py). Acertar el
fondo no suma. Solo se calcula en la escena sintética. En una imagen propia no
hay máscara conocida y la separabilidad η no mide si el objeto es correcto.

## Límites y encadenamiento

- Se procesa un plano, el gris o un canal. Dos objetos que se tocan forman una
  sola región y un objeto con sombras puede partirse.
- Otsu favorece clases de tamaño y dispersión parecidos. Un objeto muy pequeño
  apenas pesa en el histograma.
- El ruido usa siempre la misma semilla, así que las cifras se repiten.
- Los colores se repiten cada diez regiones. Usa la selección para distinguirlas.
- Si un eje supera 512 píxeles se analiza el recorte central, sin encadenar.

Desde **Experimentos**, **Usar máscara como entrada** encadena la máscara ya
filtrada por área. Para suavizar antes, aplica la mediana en
[Filtros 9D](laboratorio-9d.md) y vuelve a segmentar. Para cerrar huecos, envía
la máscara a su morfología. **Volver** conserva la entrada y el resultado previos.

```sh
python -B -m unittest discover -s tests -p 'test_otsu.py' -v
python -B -m unittest discover -s tests -p 'test_components.py' -v
python -B -m unittest discover -s tests -p 'test_segmentation*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
