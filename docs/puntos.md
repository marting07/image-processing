# Etapa 14A · Puntos con el tensor de estructura

Abre **Lena → Visión II → Puntos y líneas** (Ctrl+P) y pulsa sobre el
fondo, el borde del sombrero y una esquina. La nube de la derecha muestra los gradientes de esa ventana. ¿En
cuántas direcciones cambia la imagen?

La magnitud del gradiente es alta tanto en un borde como en una esquina. Para
distinguirlos hay que mirar los gradientes de un entorno, no de un solo píxel.
Con esta práctica empieza la unidad 1 de Visión II.

## Entregas de la etapa

| Entrega | Contenido | Estado |
| --- | --- | --- |
| 14A · Puntos | Tensor de estructura, valores propios, Harris, Shi–Tomasi y máximos locales | Esta práctica |
| 14B · Bordes | Gradiente, supresión de no máximos y umbral con histéresis | [Práctica de bordes](bordes.md) |
| 14C · Rectas | Acumulador de Hough en distancia y ángulo | [Práctica de rectas](rectas.md) |
| 14D · Círculos | Acumulador de centros con radio fijo y variable | [Práctica de círculos](circulos.md) |

Los apuntes de Calderón no incluyen un apartado de puntos. La etapa responde a
la [unidad 1 de Visión II](temario.md#visión-computacional-ii) y reutiliza las
[derivadas de gaussiana de 7D](laboratorio-7d.md).

## Tres experimentos

Cambia **Imagen** por **Esquinas conocidas**. Hay un rectángulo, una L, un
cuadrado girado 30° y un disco. Suman 14 esquinas y el disco no aporta ninguna.
Las aspas señalan su posición exacta.

1. **Encontrar las esquinas.** Con los valores iniciales aparecen las 14 y ningún
   punto sobrante. Baja **Umbral** al 5 % y salen 25 puntos, 11 de ellos
   sobrantes. Pasa a **Harris** y observa el rosa de los bordes, donde R es negativa.
2. **Ruido o detalle.** Pon **Umbral** en 20 % y **Ruido σ** en 20. Con Shi–Tomasi
   salen 7 puntos sobrantes. Con un umbral del 60 % desaparecen, pero se pierden
   3 esquinas. Vuelve al 20 % y sube **Derivada σ** a 1,5. Quedan solo las 14.
3. **El precio de suavizar.** Con ruido 0 y Shi–Tomasi, anota la distancia media a
   la esquina.

   | Derivada σ | Ventana σ | Distancia media |
   | ---: | ---: | ---: |
   | 0,6 | 0,6 | 0,73 px |
   | 1,0 | 1,5 | 2,05 px |
   | 1,5 | 2,5 | 3,33 px |

   El máximo se mete hacia el interior del ángulo al ampliar las gaussianas. La
   detección es más estable y la posición, menos exacta.

## Del gradiente al tensor

Sean gx y gy las derivadas de gaussiana y w una ventana gaussiana de suma 1. Al
desplazar la ventana un paso corto (u, v), la intensidad cambia en promedio

```text
E(u, v) ≈ Σ w (gx u + gy v)² = [u v] J [u v]ᵀ

J = [ Σ w gx²    Σ w gx gy ]
    [ Σ w gx gy  Σ w gy²   ]
```

J es simétrica y E nunca es negativa. Sus valores propios son el mayor y el menor
cambio posible para un paso de un píxel. La dirección del mayor es perpendicular
al borde. El ángulo crece hacia abajo, como en 7D, y se da en [0°, 180°).

```text
λ₁, λ₂ = (Jxx + Jyy ± √((Jxx − Jyy)² + 4 Jxy²)) / 2
θ = ½ atan2(2 Jxy, Jxx − Jyy)
```

| Ventana | λ₁ | λ₂ | Lectura |
| --- | --- | --- | --- |
| Plana | Pequeño | Pequeño | Ningún paso cambia la imagen |
| Borde | Grande | Cercano a 0 | Se puede deslizar a lo largo del borde |
| Esquina | Grande | Grande | Cualquier paso cambia la imagen |

La raíz √λ está en niveles por píxel. El visor llama plana a la ventana con √λ₁
menor que **Contraste mín.** y esquina a la que alcanza λ₂/λ₁ ≥ 0,2. Ese cociente
es un criterio de esta práctica, no un valor universal.

El [flujo de Lucas–Kanade](flujo-optico.md) resuelve un sistema con esta misma
matriz. Por eso descarta las ventanas con λ₂ pequeño y no puede medir el
movimiento a lo largo de un borde.

### Caso comprobable a mano

Toma ventanas con dos gradientes de igual peso.

| Gradientes | J | λ₁ | λ₂ | θ |
| --- | --- | ---: | ---: | ---: |
| (6, 8) y (−6, −8) | [36 48; 48 64] | 100 | 0 | 53,13° |
| (10, 0) y (6, 8) | [68 24; 24 32] | 80 | 20 | 26,57° |
| (10, 0) y (0, 10) | [50 0; 0 50] | 50 | 50 | Sin dirección única |

En la primera fila los gradientes son opuestos y su media es cero. J conserva el
borde porque usa productos. Las tres filas comparten la traza 100 y solo cambia
su reparto. La [prueba](../tests/test_structure_tensor.py) comprueba estos valores.

## Elegir los puntos

```text
Shi–Tomasi    λ₂
Harris        R = λ₁ λ₂ − k (λ₁ + λ₂)² = det J − k (traza J)²
```

[Harris y Stephens (1988)](https://doi.org/10.5244/C.2.23) evitan calcular los
valores propios. En un borde con λ₂ = 0 se obtiene R = −k λ₁², negativa. Con
λ₁ = λ₂ la respuesta vale λ²(1 − 4k), por eso k debe ser menor que 0,25.
[Shi y Tomasi (1994)](https://doi.org/10.1109/CVPR.1994.323794) usan λ₂, que
exige un cambio mínimo en todas las direcciones. No necesita k.

El [motor](../image_processing/operations/structure_tensor.py) acepta un píxel
si cumple tres condiciones.

1. Su respuesta alcanza **Umbral** respecto al máximo de la imagen.
2. Es la mayor de la ventana de lado 2 · **Separación** + 1. En un empate queda el
   primer píxel por filas.
3. Su ventana supera el contraste mínimo. Sin esta condición, una imagen casi
   lisa daría puntos, porque siempre existe un máximo relativo.

## Medir el acierto

Se emparejan primero el punto y la esquina más cercanos, hasta 4 px, y cada uno
se usa una vez. Los demás puntos sobran y las demás esquinas faltan. Las esquinas
conocidas caen entre píxeles, en coordenadas como (39,5, 39,5). Por eso un punto
entero queda al menos a 0,71 px de las del rectángulo y la L.

## Límites

- Los puntos tienen coordenadas enteras. No se ajusta la posición subpíxel.
- La escala es fija. Un vértice redondeado puede ser esquina con una ventana ancha
  y borde con una estrecha.
- El umbral es relativo. Una sola esquina muy contrastada oculta las débiles.
- No se buscan puntos en el margen que alcanzan los núcleos, 3σ por cada
  gaussiana. Allí la reflexión del borde puede crear esquinas falsas.
- El ruido usa siempre la misma semilla, así que las cifras se repiten.
- Si un eje supera 512 píxeles se analiza lo que indique el [encuadre](fotografias.md#encuadre). La salida es una
  lista de puntos y no se encadena en Experimentos.

```sh
python -B -m unittest discover -s tests -p 'test_structure_tensor.py' -v
python -B -m unittest discover -s tests -p 'test_corners*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
