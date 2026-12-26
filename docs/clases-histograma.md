# Etapa 18A · Segmentación por histogramas

Abre **Lena → Visión II → Segmentación por clases** (Ctrl+Shift+G) y elige **Regiones conocidas**.
La escena tiene un fondo grande y tres tipos de figura. ¿Se pueden recuperar las cuatro clases
mirando solo cuántos píxeles hay de cada nivel?

En la [13A](segmentacion.md) un umbral separaba dos clases. Aquí hay varias y se comparan tres
formas de repartir los niveles.

## Entregas de la etapa

La etapa 18 desarrolla la unidad 5 de [Visión II](temario.md#visión-computacional-ii), la última del
programa.

| Entrega | Tema | Estado |
| --- | --- | --- |
| 18A | Varias clases desde el histograma, por valles, Otsu y mezcla de gaussianas | Esta práctica |
| 18B | Corte mínimo en el grafo de píxeles vecinos | [Práctica de corte mínimo](corte-minimo.md) |
| 18C | Unión de regiones sobre un grafo y comparación final | [Práctica de unión de regiones](union-regiones.md) |

## Cinco experimentos

Elige **Regiones conocidas** con **Ruido σ** en 12, **Fondo ×** en 1 y cuatro clases. El acierto se
mide con el [IoU](segmentacion.md#medir-el-acierto) de cada clase y se promedia.

1. **Tres métodos.** La mezcla llega a 0,909, los valles a 0,889 y Otsu a 0,421. Cambia **Ver** a
   **Otsu multiclase**. El fondo ocupa el 80 % de la imagen y Otsu lo parte en dos.
2. **El límite del histograma.** **Parámetros verdaderos** usa la media, la desviación y el peso con
   los que se creó la escena, y también da 0,909. Los errores que quedan no se deben al ajuste, sino
   a que dos clases comparten niveles.
3. **Poco ruido.** Con σ = 8 los tres métodos superan 0,99. La diferencia aparece cuando las clases se
   tocan.
4. **Número de clases.** Con tres clases la mezcla baja a 0,603. El BIC es menor en K = 4, que es el
   número correcto. Con σ = 20 el BIC elige 5 y el criterio deja de ser fiable.
5. **Ruido desigual.** Con σ = 8 y **Fondo ×** en 3 la mezcla da 0,885 y Otsu, 0,403. La mezcla estima
   una desviación por clase y Otsu supone que se parecen.

## Valles

Como en el trabajo de
[Prewitt y Mendelsohn (1966)](https://doi.org/10.1111/j.1749-6632.1965.tb11715.x), se suaviza el
histograma hasta que quedan tantos máximos como clases y se corta en los mínimos entre ellos. Cada
pasada aplica [1, 2, 1] / 4. Si dos máximos desaparecen a la vez pueden quedar menos clases que las
pedidas. Unos pocos píxeles aislados en un extremo también forman un máximo y pueden ocupar una clase.

## Otsu con varias clases

Se minimiza la varianza dentro de las clases, el mismo criterio de
[Otsu (1979)](https://doi.org/10.1109/TSMC.1979.4310076). Probar todos los umbrales sería lento, así
que se usa programación dinámica. Sea C(i, j) la suma de cuadrados de los niveles ocupados de i a j − 1
respecto a su media.

```text
D₁(j) = C(0, j)
Dₖ(j) = mín  Dₖ₋₁(i) + C(i, j)      con k − 1 ≤ i < j
```

El resultado es el mínimo exacto y con dos clases coincide con la 13A.

## Mezcla de gaussianas

El histograma se describe como una suma de K gaussianas con peso π, media μ y desviación σ. El método
[EM (Dempster, Laird y Rubin, 1977)](https://doi.org/10.1111/j.2517-6161.1977.tb01600.x) alterna dos
pasos con los conteos h(v).

```text
E   r_k(v) = π_k N(v; μ_k, σ_k) / Σ_j π_j N(v; μ_j, σ_j)
M   n_k = Σ h(v) r_k(v)      μ_k = Σ h(v) r_k(v) v / n_k
    σ_k² = Σ h(v) r_k(v) (v − μ_k)² / n_k      π_k = n_k / N
```

La verosimilitud nunca baja, pero el método puede quedarse en un máximo local. Se empieza desde Otsu,
desde los valles y desde clases iguales, y se conserva el resultado más verosímil. Se detiene cuando la
mejora por píxel es menor que 10⁻⁷. La varianza no baja de 1/12, la que introduce redondear a enteros.

Cada nivel va a la clase con mayor r. La vista **Duda** muestra la probabilidad de equivocarse, 1 − r.
Una clase ancha puede quedarse con los dos extremos y no forma un solo intervalo.

## Elegir el número de clases

Añadir clases siempre mejora el ajuste. El criterio de
[Schwarz (1978)](https://doi.org/10.1214/aos/1176344136) descuenta los 3K − 1 parámetros libres.

```text
BIC = (3K − 1) ln N − 2 ln L
```

Se elige el menor. Los niveles de una fotografía no siguen gaussianas y suele pedir muchas clases.

## Caso comprobable a mano

- **Otsu.** Con los niveles 10, 20, 60 y 100 y tres clases, el mejor reparto es {10, 20}, {60}, {100}.
  La suma dentro de las clases es 50 y la total 5075, así que η = 0,990. Los umbrales quedan en 41 y 81.
- **Valles.** Con cuatro píxeles en 10 y cuatro en 12 hay dos máximos y el corte es 11. Una pasada deja
  1, 2, 2, 2, 1 entre 9 y 13, un solo máximo.
- **EM.** Con dos píxeles en 10, dos en 20 y dos clases iguales con medias 10 y 20 y σ = 5, el nivel 10
  pertenece a la primera con r = 1 / (1 + e⁻²) = 0,881. Tras un paso μ₁ = 11,19 y σ₁ = 3,24.

La [prueba](../tests/test_histogram_classes.py) comprueba estos valores y contrasta Otsu con una
búsqueda exhaustiva.

## Límites

- El histograma no conoce la posición. El ruido deja motas aisladas y dos objetos del mismo tono
  quedan en la misma clase. El [corte mínimo](corte-minimo.md) añade la relación entre píxeles vecinos.
- La luz desigual mezcla las clases, como en la 13A.
- Se procesa un plano, el gris o un canal, de hasta 512 × 512. El resultado no se encadena.
- En la escena cada clase conocida se empareja con la estimada de mayor IoU. En una imagen propia no
  hay clases conocidas.

```sh
python -B -m unittest discover -s tests -p 'test_histogram_classes*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
