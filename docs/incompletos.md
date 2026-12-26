# Etapa 15B · Reconstruir píxeles perdidos

Abre **Lena → Visión II → Regularización → Datos incompletos 15B…** y pulsa sobre un
píxel rosa. No hay dato en él y aun así recibe un valor. ¿De dónde sale?

La membrana une cada píxel con su observación y con sus vecinos. Si la observación se
pierde quedan los vecinos, que transmiten la información de los datos cercanos. La
imagen completa no participa en el cálculo. Solo sirve para medir el error.

La práctica continúa la [unidad 2 de Visión II](regularizacion.md#entregas-de-la-etapa).

## Cuatro experimentos

Elige **Escena conocida** y pon **Ruido σ** en 10. Deja **λ** en 0,5, **Inicio** en la
media de los datos, **Tolerancia** en 1e-4 y **Máximo** en 300.

1. **Pérdida al azar.** Con el 50 % perdido, el RMSE en esos píxeles es 6,05. Rellenarlos
   con la media de los datos da 32,11. Con el 90 % perdido sube a 9,08.
2. **Bloques.** Elige **Bloques** con 25 %. Se pierden cuadrados de 32 × 32 y el RMSE en
   ellos es 16,07. Se han perdido menos píxeles que antes, pero los datos quedan lejos. El
   interior toma una transición suave que no sabe dónde estaba el contorno.
3. **Convergencia.** En esos bloques Gauss–Seidel necesita 194 iteraciones y el gradiente
   conjugado 60. Con la pérdida al azar del 50 % son 26 y 19. Un hueco grande recibe la
   información desde su orilla, píxel a píxel. Vuelve al azar con λ = 0,1 y ganará
   Gauss–Seidel, con 13 frente a 17.
4. **Fourier.** En **Ver** elige **Fourier**. La imagen sale oscura, con un RMSE de 70,92 en
   los perdidos del primer experimento. Solo sabe resolver el caso completo y toma cada
   hueco como un cero observado.

## La ecuación

Sea mᵢ = 1 si hay dato y mᵢ = 0 si se perdió.

```text
U(f) = Σ mᵢ (fᵢ − gᵢ)² + λ Σ (fᵢ − fⱼ)²

(mᵢ + nᵢ λ) fᵢ − λ Σ fⱼ = mᵢ gᵢ
```

En un píxel perdido λ se cancela y queda fᵢ = Σ fⱼ / nᵢ, la media de sus vecinos. Por eso
en un hueco no aparecen máximos ni mínimos nuevos.

La solución es única si λ > 0 y queda al menos un dato. Sin ninguno cualquier constante
tiene energía cero. Cuando λ se acerca a cero los datos se respetan y los huecos se
interpolan.

**¿Por qué no Fourier?** La división por frecuencias exige el mismo renglón en todos los
píxeles. Aquí mᵢ cambia de uno a otro. Los métodos de [15A](regularizacion.md) solo
necesitan aplicar la matriz y sirven sin cambios.

## Caso comprobable a mano

Toma una fila de tres píxeles con λ = 1, datos 8 y 2 en los extremos y el centro perdido.

```text
 2f₀ −  f₁       = 8
− f₀ + 2f₁ −  f₂ = 0        f = (6,5, 5, 3,5)
     −  f₁ + 2f₂ = 2
```

El centro es la media de 6,5 y 3,5. La energía es 4,5 + 4,5 = 9. Con λ casi nulo se obtiene
(8, 5, 2). Si el hueco se trata como un cero observado sale (5,25, 2,5, 2,25). La
[prueba](../tests/test_incomplete.py) comprueba los tres resultados.

## La pérdida

- **Al azar.** Cada píxel se pierde con la probabilidad indicada y semilla fija. El número
  exacto aparece en el resumen.
- **Bloques.** Hay un cuadrado centrado en cada celda de 64 × 64. Su lado es 64 √p, para
  que ocupe la fracción p.
- **Medidas.** El RMSE se separa entre perdidos y observados. En la escena se compara con
  la versión sin ruido y en una imagen, con ella misma.

## Límites

- Hay que saber qué píxeles faltan. Aquí no se detectan.
- La membrana no continúa contornos ni textura dentro de un hueco.
- La tolerancia mide el residuo de toda la imagen. En los bloques, Gauss–Seidel se detiene
  con un RMSE de 16,49 en los perdidos, algo distinto de los 16,07 del gradiente conjugado.
- El borde es libre y se analiza el [encuadre](fotografias.md#encuadre) elegido con lados potencia de dos, hasta 256.
- El resultado no se encadena.

```sh
python -B -m unittest discover -s tests -p 'test_incomplete*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
