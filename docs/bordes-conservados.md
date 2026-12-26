# Etapa 15C · Suavizar sin difuminar los bordes

Abre **Lena → Visión II → Regularización → Bordes 15C…** y pulsa sobre un contorno. En la
gráfica, el vecino del otro lado queda a la derecha y su conexión vale casi cero. ¿Qué
pasaría si valiera uno?

La membrana cobra el cuadrado de cada salto. Un borde de 80 niveles cuesta 1600 veces más
que un cambio de 2, así que la solución lo reparte entre varios píxeles y lo difumina. Aquí
se usa un coste que crece menos en los saltos grandes. Es la regularización que conserva
bordes de [Charbonnier y colaboradores (1997)](https://webcms.i3s.unice.fr/Michel_Barlaud/sites/mbarlaud/files/2023-11/IEEE_IP_1997.pdf).

Con esta práctica termina la [unidad 2 de Visión II](regularizacion.md#entregas-de-la-etapa).

## Cuatro experimentos

Elige **Escena conocida** con **Ruido σ** en 20. Deja **λ** en 5, **Inicio** en la membrana
y **Pasos** en 30. El RMSE con ruido es 20,02.

1. **Convexo.** Con δ = 5 converge en 6 pasos y el RMSE es 4,13. La membrana con el mismo λ
   da 7,15 y su mejor valor en [15A](regularizacion.md), con λ = 2, fue 6,53. Junto a los
   contornos el error baja de 27,59 a 13,57.
2. **Escala.** Con δ = 2 el RMSE sube a 5,68 porque también se conserva parte del ruido. Con
   δ = 20 sube a 6,64 y el resultado se parece a la membrana.
3. **No convexo.** Cambia el modelo y pon δ = 20. El RMSE baja a 3,61. Este modelo casi corta
   la conexión en un salto grande.
4. **Inicio.** Con el modelo no convexo elige **Observación g**. El RMSE es 4,08 y la energía
   final 2,631e7, algo mayor que los 2,616e7 de antes. Se detuvo en otra solución. Repite la
   prueba con el convexo y δ = 5. Ambos inicios llegan a la misma energía.

## La energía

```text
U(f) = Σ mᵢ (fᵢ − gᵢ)² + λ Σ ρ(fᵢ − fⱼ)
```

| Modelo | ρ(d) | Factor w(d) = ρ′(d) / 2d |
| --- | --- | --- |
| Cuadrático | d² | 1 |
| Convexo | 2δ² (√(1 + d²/δ²) − 1) | 1 / √(1 + d²/δ²) |
| No convexo | d² / (1 + d²/δ²) | 1 / (1 + d²/δ²)² |

Los tres valen casi d² si el salto es pequeño frente a δ. Para saltos grandes el convexo
crece como |d| y el no convexo se acerca al límite δ².

## Resolver por pasos

La ecuación ya no es lineal porque los factores dependen de la solución. Se alternan dos
operaciones.

1. Con f fija, calcular el factor de cada conexión.
2. Con los factores fijos, resolver (M + λL_w) f = Mg con el gradiente conjugado de 15A.

Cada paso minimiza una cuadrática que toca a la energía en la f actual y queda por encima en
las demás. Por eso la energía no aumenta. Se detiene cuando el cambio relativo de f baja de
0,001. El sistema interior se resuelve hasta un residuo relativo de 0,0001.

Con el modelo convexo la solución es única. Con el no convexo hay varios mínimos locales y el
inicio decide cuál se alcanza.

## Caso comprobable a mano

Toma dos píxeles, g = (0, 15), con el modelo convexo, δ = 4 y λ = 2,5. Prueba f = (6, 9).

- El salto es 3 y su factor 1 / √(1 + 9/16) = 0,8.
- El primer renglón es 6 + 2,5 · 0,8 · (6 − 9) = 0, que coincide con g₀.
- El segundo es 9 + 2,5 · 0,8 · (9 − 6) = 15, que coincide con g₁.

El coste es ρ(3) = 32 (1,25 − 1) = 8 y la energía 36 + 36 + 2,5 · 8 = 92. La membrana daría
(6,25, 8,75), con un salto menor. La [prueba](../tests/test_edge_preserving.py) comprueba
estos valores y que el no convexo conserva casi entero un salto de 50 niveles.

## Medidas

- **Conexiones.** Cada píxel muestra el factor más débil de los que lo unen con su derecha y
  con el de abajo. Los contornos aparecen oscuros.
- **RMSE junto a contornos.** Usa los píxeles cuyo valor sin ruido difiere del de algún
  vecino. El resto de la escena se mide aparte.

## Límites

- δ debe quedar entre el ruido que sobrevive y el salto de los bordes. Un borde débil puede
  suavizarse como si fuera ruido.
- Con el modelo no convexo y δ = 8 no converge en 30 pasos y el RMSE es 9,56. Conserva
  píxeles ruidosos aislados.
- Una rampa suave puede volverse escalonada.
- Cada paso resuelve un sistema. El modelo no convexo suele tardar el doble o más.
- El borde es libre, se analiza el [encuadre](fotografias.md#encuadre) elegido de hasta 256 × 256 y el resultado no se
  encadena.

```sh
python -B -m unittest discover -s tests -p 'test_edge_preserving*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
