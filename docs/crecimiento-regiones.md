# Etapa 13B · Crecimiento de regiones desde semillas

Abre **Segmentar → Semillas 13B…** y pulsa la entrada sobre un objeto. La
semilla incorpora vecinos parecidos hasta que ninguno cumple la tolerancia.
El [umbral de 13A](segmentacion.md) decide cada píxel solo por su nivel. Aquí
importa también desde dónde se llega. ¿Qué ocurre si el borde es débil?

## Tres experimentos

En **Segmentar**, elige **Figuras conocidas** y pon **Luz** en 100. Abre
**Semillas 13B…**. Hay una semilla dentro de cada figura.

1. **Luz desigual.** Con **Ruido σ** 0, Otsu daba un IoU de 0,4290. Con la media
   de la región y τ = 30 se recuperan los 12 849 píxeles, con IoU = 1. Cada
   figura tiene su propia referencia y no comparte un umbral con las demás.
2. **Derrame.** Vuelve, pon σ = 10 y abre de nuevo las semillas. Compara con el
   **Píxel vecino**. Con τ = 25 el IoU es 0,9993. Con τ = 30 baja a 0,1991. El
   ruido abre un paso en el borde del anillo y la región invade el fondo hasta
   54 724 píxeles. Con la media y τ = 30 el IoU es 0,9820.
3. **Suavizar antes.** Usa Luz 0, σ = 20, la media y τ = 40. Los huecos dejan el
   IoU en 0,954. Con **Mediana previa** de 3 × 3 sube a 0,996.

En **Orden de crecimiento** la semilla es blanca y el tono se oscurece con el
número de pasos. En el derrame se ve por dónde salió la región.

## Tres maneras de comparar

Sea p un píxel admitido, q un vecino sin asignar, s la semilla y R su región.
Se admite q si la diferencia con la referencia no supera la tolerancia τ.

```text
Nivel de la semilla    |I(q) − I(s)| ≤ τ
Media de la región     |I(q) − S/n| ≤ τ     S = Σ_R I,  n = área de R
Píxel vecino           |I(q) − I(p)| ≤ τ
```

| Referencia | Ventaja | Riesgo |
| --- | --- | --- |
| Semilla | El rango admitido es fijo, de I(s) − τ a I(s) + τ | Depende del ruido en un solo píxel |
| Media | Promedia el ruido y se adapta a la región | El resultado depende del orden de visita |
| Vecino | Sigue cambios graduales de luz | Un solo paso débil en el borde produce el derrame |

La [implementación](../image_processing/operations/region_growing.py) compara la
media con enteros, |n I(q) − S| ≤ τ n, y la actualiza con cada admisión.

### Caso comprobable a mano

Toma la fila 10, 14, 18, 22, 60 con la semilla en 10 y τ = 6.

- **Semilla.** Admite 14. La diferencia de 18 es 8. Quedan 2 píxeles.
- **Media.** Admite 14 y la media pasa a 12. Admite 18 y pasa a 14. La
  diferencia de 22 es 8. Quedan 3 píxeles.
- **Vecino.** Cada paso vale 4 y llega hasta 22. El salto a 60 vale 38. Quedan 4.

La [prueba](../tests/test_region_growing.py) comprueba los tres casos.

## Orden de crecimiento

Todas las semillas entran en una sola cola en el orden en que se colocaron. Se
extrae el primer píxel, se revisan sus vecinos por filas y los admitidos pasan
al final. Un píxel rechazado puede volver a evaluarse desde otro vecino.

Cada píxel pertenece a la primera región que lo admite. En una fila uniforme de
siete píxeles con semillas en los extremos, la primera toma cuatro y la segunda
tres. Dos semillas en el mismo objeto lo reparten, sin fundirse.

[Adams y Bischof (1994)](https://doi.org/10.1109/34.295913) atienden primero al
píxel más parecido a su región, sin tolerancia, hasta asignar toda la imagen.
Aquí se conserva la cola simple para seguir los pasos a mano, y puede quedar
fondo sin asignar.

## Límites y encadenamiento

- Se admiten hasta diez semillas, una por color. Se colocan a mano.
- Se crece sobre el plano elegido en Segmentar, de hasta 512 × 512, tras la
  mediana si se solicita. Una mediana grande redondea las esquinas.
- La tolerancia es la misma para todas las semillas.
- El IoU solo existe para las figuras conocidas.

Desde **Experimentos**, **Usar máscara como entrada** encadena la unión de las
regiones. **Volver** regresa a Segmentar sin cambiar su resultado.

```sh
python -B -m unittest discover -s tests -p 'test_region_growing*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
