# Etapa 19A · Reconocimiento de figuras

Abre **Lena → Visión II → Reconocer figuras** (Ctrl+Shift+R) y elige **Figuras conocidas**. La hoja tiene
círculos, elipses, cuadrados, rectángulos, triángulos y estrellas. ¿Qué medidas bastan para saber cuál es
cada una si están giradas y cambian de tamaño?

Las etapas anteriores separaron las regiones. Aquí se les da un nombre.

## Entregas de la etapa

La etapa 19 empieza el [tercer plan](temario.md#tercer-plan-del-proyecto--reconocimiento-general-y-facial).
No pertenece a los programas de Visión I y II.

| Entrega | Tema | Estado |
| --- | --- | --- |
| 19A | Medidas de una figura y clase más cercana | Esta práctica |
| 19B | Rechazo de figuras desconocidas y vecinos más cercanos | [Práctica de desconocidas](desconocidas.md) |

## Seis experimentos

Deja ruido 10, giro ± 45°, tamaño ± 30 %, cuatro figuras base y la unidad **Desviación en la clase**.

1. **Tres conjuntos de medidas.** Las que no dependen del giro aciertan 98,6 % en prueba. El área y la
   caja, 70,8 %. Cambia **Medidas** y mira en la gráfica cómo se mezclan las clases.
2. **Sin variaciones.** Pon ruido, giro y tamaño en 0. El área y la caja aciertan 100 % y se eligen en
   validación. Unas medidas sirven o no según lo que cambia en las imágenes.
3. **Más medidas.** Vuelve al primer caso. Las seis juntas aciertan 97,2 % en prueba y 93,1 % en
   validación, menos que las tres que no dependen del giro. Las que varían sin motivo añaden distancia.
4. **La unidad.** Sin ruido, con giro ± 180° y tamaño ± 50 %, las tres medidas aciertan 100 %. Con
   **Desviación total** bajan a 93,1 % y los cinco errores confunden elipses con rectángulos.
5. **Pocas muestras.** En el primer caso, entrena con una sola figura base. La prueba baja a 87,5 %.
6. **El ruido.** Con ruido 20 aciertan 98,6 %, con 30 bajan a 73,6 % y con 40 a 40,3 %. El umbral deja
   figuras rotas o pegadas al fondo, y ninguna medida lo arregla después.

## Seis medidas

| Medida | Cálculo | Depende del giro |
| --- | --- | --- |
| Área | Número de píxeles A | No, pero sí del tamaño |
| Proporción de la caja | Lado menor entre lado mayor | Sí |
| Ocupación de la caja | A entre el área de la caja | Sí |
| Relleno de la elipse | A² / (4π √(μ₂₀ μ₀₂ − μ₁₁²)) | No |
| Alargamiento | √(λ menor / λ mayor) | No |
| Solidez | A entre los píxeles de la envolvente convexa | No |

Los segundos momentos se toman respecto al centroide.

```text
μ₂₀ = Σ (x − x̄)² + A/12
μ₀₂ = Σ (y − ȳ)² + A/12
μ₁₁ = Σ (x − x̄)(y − ȳ)
```

El término A/12 es el momento de cada píxel, que se trata como un cuadrado de lado 1. λ son los valores
propios de la matriz de momentos. Hay una elipse con los mismos momentos que la figura. El alargamiento
es el cociente de sus ejes y el relleno compara las áreas.

El relleno vale 1 en cualquier elipse, 3/π = 0,955 en cualquier rectángulo y 3√3/(2π) = 0,827 en
cualquier triángulo. No cambia con el giro, la escala ni una transformación afín. Su inverso al cuadrado es,
salvo una constante, el primer invariante afín de
[Flusser y Suk (1993)](https://doi.org/10.1016/0031-3203(93)90098-H).

## La clase más cercana

Cada medida se divide entre su desviación para poder sumarlas. La clase se representa con la media de
sus muestras y se elige la de menor distancia.

```text
z = (medida − media) / σ
d_k² = Σ (z − z_k)²
```

Con la desviación total, σ mide la separación entre todas las muestras. Con la desviación en la clase,
mide cuánto varía una misma figura. Entre elipses y rectángulos el relleno solo cambia 0,045, pero dentro
de cada clase casi no varía. Al dividir entre esa variación, la diferencia cuenta.

## Entrenamiento, validación y prueba

Cada parte tiene 72 figuras. Son cuatro figuras base por clase, con tres versiones de cada una. Las
versiones de una figura base quedan en la misma parte.

- El **entrenamiento** calcula las medias, las desviaciones y los centros.
- La **validación** elige el conjunto de medidas. Si hay empate gana el primero de la lista.
- La **prueba** solo mide. No interviene en ninguna decisión del método.

En la matriz de confusión cada fila es la clase verdadera y cada columna, la asignada. **Sin** cuenta las
figuras que el umbral no encontró. Una figura cambia el resultado en 1,4 puntos, así que las diferencias
pequeñas no significan mucho.

## Decisiones numéricas

- Cada hoja se segmenta con [Otsu](segmentacion.md) y regiones de 8 vecinos de al menos 40 píxeles.
- La región mayor de cada celda representa a su figura.
- La envolvente se calcula sobre los centros de los píxeles. Los puntos enteros que contiene se cuentan
  con el teorema de Pick, I + B = A + B/2 + 1. Así una figura convexa da 1 con cualquier tamaño.
- Una medida que no varía se deja sin dividir.

## Caso comprobable a mano

**Un rectángulo de 3 × 2 píxeles.** A = 6.

- μ₂₀ = 2 · (1 + 0 + 1) + 6/12 = 4,5 y μ₀₂ = 6 · 0,25 + 6/12 = 2.
- El relleno es 36 / (4π √9) = 3/π.
- El alargamiento es √(2 / 4,5) = 2/3 y la solidez, 1.

**Una U de 3 × 2 sin el píxel central de arriba.** Tiene 5 píxeles. En su envolvente caben 6 y la solidez
es 5/6.

**Dos clases con una medida.** Las muestras de A son 1 y 3, y las de B, 7 y 9. La media es 5 y la
desviación en la clase, 1. Los centros quedan en −3 y 3. Una figura que mide 4 pasa a −1. Está a 2 de A y a
4 de B, así que se asigna a A.

La [prueba](../tests/test_shape_recognition.py) comprueba los tres ejemplos.

## Tus propias imágenes

Con **Imagen** se separan las figuras de la entrada con el umbral de Otsu. El fondo es el lado del umbral
que ocupa más borde. Conviene un dibujo o una foto con figuras lisas sobre un fondo uniforme. El
entrenamiento sigue siendo sintético.

## Límites

- Toda figura recibe una clase, aunque no se parezca a ninguna. La [19B](desconocidas.md) añade el
  rechazo. Un anillo se asigna a la estrella, porque
  es la única clase con huecos en su envolvente.
- Se omiten las figuras que tocan el borde. Dos figuras que se tocan cuentan como una.
- Un cuadrado visto en perspectiva puede pasar por rectángulo.
- Las figuras son sintéticas y de una sola forma de dibujarlas. Los porcentajes no se trasladan a
  fotografías. En una foto pública de monedas solo 13 de las 23 regiones se asignaron al círculo, porque el
  umbral recorta las monedas con sombra.

```sh
python -B -m unittest discover -s tests -p 'test_shape_recognition*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
