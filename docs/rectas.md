# Etapa 14C · Rectas con la transformada de Hough

Abre **Lena → Visión II → Puntos y líneas → Bordes 14B… → Rectas 14C…** y
pulsa sobre un segmento. En el acumulador se marca su celda. La curva azul muestra las rectas que pasan por el
píxel elegido. ¿Por qué cruza esa celda?

El mapa de 14B dice qué píxeles son borde, pero no cuáles forman una recta. En la
transformada de Hough cada borde vota por todas las rectas que podrían contenerlo.
Las que explican muchos bordes reúnen muchos votos, aunque el contorno tenga
huecos. Se usa la forma con ángulo y distancia de
[Duda y Hart (1972)](https://doi.org/10.1145/361237.361242).

Los apuntes de Calderón no incluyen este método. La etapa pertenece a la
[unidad 1 de Visión II](temario.md#hough-en-la-primera-unidad).

## Cuatro experimentos

Elige **Lados conocidos**. Es la escena de [14A](puntos.md), con catorce lados
rectos y un disco que no debe producir rectas. Pon **Ruido σ** en 0, **σ** en 1 y
**Umbral alto** en 12.

1. **Votar con el gradiente.** Con los demás valores iniciales aparecen los 14
   lados sin sobrantes, con errores medios de 0,04° y 0,34 px. Con **Todos los
   ángulos** los votos pasan de 20 646 a 183 960 y sobran ocho segmentos sobre
   el disco. Con el gradiente solo cuentan los bordes cuya normal coincide con la
   recta, y en una curva sus tramos no alcanzan la longitud mínima.
2. **Duplicados.** Vuelve a **Gradiente ± 10°** y elige **Ventana**. Falta el lado
   superior de la L. Está a 4 px en ρ del lado superior del rectángulo, que tiene
   más votos y lo suprime. **Retirar votos** conserva ambos.
3. **Huecos.** Vuelve a **Retirar votos** y pon **Ruido σ** en 10. Con hueco 4 se
   hallan 13 lados sin sobrantes. Con hueco 2 quedan 12 y sobran dos fragmentos.
4. **Ruido.** Sube **Ruido σ** a 20. Entran 12 582 bordes, casi todos falsos. Aun
   así se hallan los 14 lados, con tres segmentos sobrantes. Con **σ** en 1,5 quedan
   1015 bordes, los 14 lados y ningún sobrante.

## El modelo

```text
ρ = x cos θ + y sin θ        0° ≤ θ < 180°
```

θ es la dirección de la normal y ρ la distancia con signo desde el centro del
píxel (0, 0). Con x fija y pendiente infinita la expresión sigue siendo válida. Un
borde (x, y) traza una sinusoide en el plano (θ, ρ). Las sinusoides de los puntos
de una recta se cortan en su celda.

- **Votar.** Para cada borde y cada θ se redondea ρ a la celda más próxima, con los
  empates hacia +∞. **Gradiente ± 10°** solo recorre los ángulos próximos a la
  normal medida en 14B.
- **Ciclo.** Las parejas (ρ, θ) y (−ρ, θ + 180°) son la misma recta. Al buscar
  máximos cerca de 180° se continúa en 0° con el signo de ρ cambiado.

## Quitar duplicados

Una recta gruesa o ruidosa reparte sus votos en celdas vecinas.

| Criterio | Regla |
| --- | --- |
| Ventana | Una celda se acepta si es la mayor en ± separación de ρ y ± 10° de θ |
| Retirar votos | Se toma la celda mayor, se restan los votos de sus segmentos y se repite |

En un empate queda el menor ángulo y después la menor distancia. El segundo criterio
separa rectas próximas, pero recorre el acumulador una vez por recta.

## De la recta al segmento

La recta es infinita. Los bordes a 1,5 px o menos se ordenan por su posición
a lo largo de ella. Donde dos seguidos distan más que el hueco se corta. Se
conservan los tramos con la longitud mínima.

En un lado de 24 px caben varios ángulos dentro de la misma celda. Por eso cada
segmento se ajusta después a sus bordes. La recta pasa por el centroide en la
dirección de mayor dispersión, que es un vector propio como los de
[14A](puntos.md). El panel muestra la celda y el ajuste.

## Caso comprobable a mano

Toma cinco bordes en la columna x = 2, con y de 0 a 4.

| θ | ρ de cada punto | Celdas |
| --- | --- | --- |
| 0° | 2, 2, 2, 2, 2 | Cinco votos en ρ = 2 |
| 45° | 1,41 2,12 2,83 3,54 4,24 | 1, 2, 3, 4, 4 |
| 90° | 0, 1, 2, 3, 4 | Un voto en cada una |
| 135° | −1,41 −0,71 0 0,71 1,41 | −1, −1, 0, 1, 1 |

La recta es x = 2. La [prueba](../tests/test_hough_lines.py) comprueba la tabla
completa, el paso por 180°, los empates, los huecos y el ajuste de (0, 0), (2, 1) y
(4, 2), con θ = 116,57° y ρ = 0.

## Medir los lados

Un segmento explica un lado si gira 3° o menos, dista 2 px o menos y cubre al menos
la mitad. Cada uno se empareja una sola vez, empezando por los más próximos. Los
lados del rectángulo y la L pasan entre píxeles, de modo que sus bordes quedan a
0,5 px aunque no haya ruido.

## Límites

- El mínimo de votos es absoluto. Un lado corto necesita un valor bajo, que también
  admite alineaciones casuales.
- Con ruido 10 falta el lado superior de la L. Sus bordes ondulan entre dos filas y
  no reúnen 15 votos en una celda. Con 12 aparece, junto a tres sobrantes.
- Los contornos curvos dan segmentos cortos. En Lena no todos los que aparecen son
  rectas de la escena.
- Se muestran como máximo 100 rectas.
- La salida es una lista y no se encadena como imagen. Si un eje supera 512 píxeles
  se analiza lo que indique el [encuadre](fotografias.md#encuadre).

```sh
python -B -m unittest discover -s tests -p 'test_*lines*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
