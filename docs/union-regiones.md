# Etapa 18C · Segmentación por unión de regiones

Abre **Lena → Visión II → Segmentación por clases → Unión de regiones 18C…** y elige **Regiones
conocidas**. En la [18A](clases-histograma.md) y la [18B](corte-minimo.md) primero se estimaban las
clases y después se decidía cada píxel. ¿Qué cambia si primero se forman las regiones?

Es la tercera entrega de la [etapa 18](clases-histograma.md#entregas-de-la-etapa) y la última de
Visión II.

## Cinco experimentos

Elige **Regiones conocidas** con cuatro clases, λ = 5000, k = 50 y mínimo 50. La escena tiene siete
regiones, porque el fondo también aparece dentro del anillo.

1. **Donde falla el histograma.** Con ruido 20, la 18A da un IoU medio de 0,522 y el corte, 0,652. La
   unión por energía llega a 0,994 y encuentra las siete regiones.
2. **Poco ruido.** Con ruido 12 el corte y la unión por energía dan 0,999. Si las clases se estiman
   bien, los dos caminos llegan casi al mismo resultado.
3. **Dos criterios.** Con ruido 20 la unión por aristas da 0,964, pero deja 437 regiones. Muchas son
   motas que solo se unieron por el tamaño mínimo.
4. **La escala.** Con λ = 1000 y ruido 20 quedan 93 regiones. Con λ = 20 000 quedan cinco y el IoU baja a
   0,871, porque se pierden dos regiones verdaderas.
5. **Ruido desigual.** Con ruido 8 y **Fondo ×** en 3 el corte da 0,996 y la unión, 0,994. El corte usa la
   desviación de cada clase y la unión solo compara medias.

## Comparación final

IoU medio con cuatro clases y los valores iniciales de cada método, sin usar los parámetros verdaderos.

| Escena | Sin vecinos 18A | Corte 18B | Aristas | Energía |
| --- | --- | --- | --- | --- |
| Ruido 12 | 0,909 | 0,999 | 0,994 | 0,999 |
| Ruido 20 | 0,522 | 0,652 | 0,964 | 0,994 |
| Ruido 30 | 0,257 | 0,387 | 0,932 | 0,982 |
| Ruido 8, fondo × 3 | 0,885 | 0,996 | 0,982 | 0,994 |

La media de una región de n píxeles tiene una desviación σ/√n. Por eso las clases se distinguen
mejor en las medias que en los píxeles. La escena favorece a la unión, porque cada región tiene un tono
constante.

## Unión por aristas

El método de [Felzenszwalb y Huttenlocher (2004)](https://doi.org/10.1023/B:VISI.0000022288.19776.77)
da a cada par de vecinos el peso |vₚ − v_q| y recorre las aristas de menor a mayor. Dos regiones se unen
si la arista cumple

```text
w ≤ mín(Int(A) + k/|A|, Int(B) + k/|B|)
```

Int es la mayor arista usada dentro de la región. El término k/|A| facilita las primeras uniones. Al
final, cada región menor que el mínimo se une por su arista más débil. El artículo suaviza antes la
imagen y aquí se usa sin suavizar.

## Unión por energía

Se busca una imagen constante por regiones con poca frontera, el modelo de Mumford y Shah en su versión
más simple.

```text
E = Σ (v − μ_región)² + λ · frontera
```

Unir A y B elimina su frontera común ℓ y añade error. Conviene hacerlo si

```text
|A||B| / (|A| + |B|) · (μ_A − μ_B)² / ℓ ≤ λ
```

Como en [Koepfler, Lopez y Morel (1994)](https://doi.org/10.1137/0731015), se empieza con un límite
pequeño y se aumenta. El [motor](../image_processing/operations/region_merging.py) usa 12 niveles, cada
uno el doble del anterior. En cada pasada una región se une con la vecina más barata. Al terminar ninguna
pareja vecina cumple la condición, aunque no se asegura el mínimo global.

Este λ se mide en niveles al cuadrado y no se puede comparar con el de la 18B.

## De regiones a clases

Las medias de las regiones, pesadas por su tamaño, forman un histograma. El
[Otsu multiclase de la 18A](clases-histograma.md#otsu-con-varias-clases) lo reparte en clases. Dos
regiones separadas pueden quedar así en la misma clase.

## Caso comprobable a mano

- **Dos regiones.** En la fila 10, 12, 30, 31 las parejas de los extremos se unen. Las medias son 11 y
  30,5. Unir las dos regiones añade 2 · 2 / 4 · 19,5² = 380,25, así que con λ = 380 siguen separadas.
- **Rampa.** En la fila 10, 14, 18, 22 todas las aristas valen 4. Con k = 4 la unión por aristas forma una
  sola región. Por energía con λ = 20 quedan {10, 14} y {18, 22}, porque unirlas añade 64.

La [prueba](../tests/test_region_merging.py) comprueba estos valores. En planos aleatorios revisa que las
regiones sean conexas y que no quede ninguna unión por debajo de λ.

## Límites

- Un cambio gradual de luz se divide en escalones con la energía y se atraviesa con las aristas.
- λ, k y el número de clases se eligen a mano.
- La textura no tiene un tono constante y se divide o se mezcla con lo que la rodea.
- Se procesan hasta 256 × 256 píxeles según el [encuadre](fotografias.md#encuadre). El resultado no se encadena.

```sh
python -B -m unittest discover -s tests -p 'test_region_merging*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
