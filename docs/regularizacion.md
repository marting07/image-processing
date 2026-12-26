# Etapa 15A · Una ecuación y tres métodos

Abre **Lena → Visión II → Regularización** (Ctrl+U) y pon **Máximo** en 5. La
solución de Gauss–Seidel sale oscura y la del gradiente conjugado casi terminada.
Las dos resuelven la misma ecuación. ¿Qué les falta a cinco pasos?

La [membrana de 9E](membrana-9e.md) elimina ruido buscando la imagen f que minimiza
una energía. Allí se resolvió con Fourier. Aquí se compara con dos métodos que
parten de una imagen inicial y la corrigen. Estos siguen sirviendo cuando el modelo
cambia de un píxel a otro y Fourier ya no puede usarse, como en [15B](incompletos.md).

## Entregas de la etapa

Corresponden a la [unidad 2 de Visión II](temario.md#visión-computacional-ii).

| Entrega | Contenido | Estado |
| --- | --- | --- |
| 15A · Métodos | Gauss–Seidel, gradiente conjugado y Fourier sobre la membrana | Esta práctica |
| 15B · Datos incompletos | Reconstruir píxeles perdidos, sin solución directa de Fourier | [Práctica de datos incompletos](incompletos.md) |
| 15C · Bordes | Reducir la suavidad donde hay un salto | [Práctica de bordes conservados](bordes-conservados.md) |

## Cuatro experimentos

Elige **Escena conocida**. Deja **Ruido σ** en 20, **λ** en 2, **Borde** libre,
**Inicio** en cero, **Tolerancia** en 1e-4 y **Máximo** en 200.

1. **Mismo resultado.** Gauss–Seidel necesita 42 iteraciones y el gradiente conjugado
   18. Ambas soluciones quedan a menos de 0,01 niveles RMS de Fourier. El RMSE frente
   a la escena limpia baja de 20,02 a 6,53.
2. **Más suavidad.** Cambia λ y compara las curvas.

   | λ | Gauss–Seidel | Gradiente conjugado | RMSE |
   | --- | --- | --- | --- |
   | 0,5 | 14 | 9 | 8,87 |
   | 2 | 42 | 18 | 6,53 |
   | 10 | 188 | 40 | 8,33 |

   Resolver mejor la ecuación no mejora un λ inadecuado. Con 10 el error está en los
   bordes, que la membrana difumina.
3. **Inicio.** Con λ = 2 elige **Observación g**. Gauss–Seidel baja a 21 iteraciones
   porque el nivel medio ya es correcto. El gradiente conjugado baja a 17.
4. **Parar antes.** Vuelve a **Cero** y pon **Máximo** en 5. El residuo relativo es
   0,32 con Gauss–Seidel y 0,042 con el gradiente conjugado. El RMSE de este último es
   6,46, algo menor que el de la solución exacta. El residuo mide la ecuación y el RMSE,
   la reconstrucción. No tienen por qué mejorar juntos.

## La ecuación

```text
U(f) = Σ (fᵢ − gᵢ)² + λ Σ (fᵢ − fⱼ)²        parejas de vecinos (i, j)

(1 + nᵢ λ) fᵢ − λ Σ fⱼ = gᵢ                 un renglón de (I + λL) f = g
```

nᵢ es el número de vecinos. En el borde libre un píxel del lado tiene tres y una
esquina, dos. En el periódico todos tienen cuatro.

## Los tres métodos

- **Gauss–Seidel.** Despeja fᵢ y recorre los píxeles por filas. Usa de inmediato los
  valores ya corregidos. En cada barrido la información avanza poco en contra del
  recorrido y las zonas extensas tardan en alcanzar su nivel.
- **Gradiente conjugado.** Minimiza U a lo largo de una dirección y elige la siguiente
  sin estropear lo ya minimizado. En aritmética exacta termina en tantos pasos como
  incógnitas, y en la práctica mucho antes.
- **Fourier.** Divide cada frecuencia entre 1 + λ por la respuesta de L. No itera, pero
  exige el mismo renglón en todos los píxeles y un borde periódico. El borde libre se
  consigue reflejando la imagen hasta doblar sus lados. En la unión los vecinos son
  iguales y su diferencia es cero.

Con borde periódico se conoce la velocidad de los dos primeros. Lejos del inicio, cada
iteración multiplica el error aproximadamente por

```text
Gauss–Seidel           (4λ / (1 + 4λ))²
Gradiente conjugado    (√κ − 1) / (√κ + 1),   κ = 1 + 8λ       cota
```

Con λ = 2 son 0,79 y 0,61. Con λ = 10 son 0,95 y 0,80. Por eso el primero empeora más
al subir λ. Una iteración del gradiente conjugado hace además varias sumas sobre toda
la imagen, así que las iteraciones no equivalen a tiempo.

## Caso comprobable a mano

Toma una fila de tres píxeles, g = (8, 0, 0), con λ = 1 y borde libre.

```text
 2f₀ −  f₁       = 8
− f₀ + 3f₁ −  f₂ = 0        f = (5, 2, 1)
     −  f₁ + 2f₂ = 0
```

| Paso | Gauss–Seidel desde cero | Gradiente conjugado desde cero |
| --- | --- | --- |
| 1 | (4, 4/3, 2/3) | (4, 0, 0) |
| 2 | (14/3, 16/9, 8/9) | (4,8, 1,6, 0) |
| 3 | Sigue acercándose | (5, 2, 1) |

La energía baja de 64 en g a 14 + 10 = 24. La [prueba](../tests/test_regularization.py)
comprueba cada paso y las soluciones libre y periódica de [9E](membrana-9e.md).

## Medidas y parada

- **Residuo relativo.** ‖g − (I + λL)f‖ / ‖g‖. Los métodos paran al alcanzar la
  tolerancia o el máximo de iteraciones.
- **Distancia a Fourier.** La vista se escala con su propio máximo, que aparece en el
  título. Si las tres coinciden, el blanco corresponde a milésimas de nivel.
- **RMSE.** Solo se calcula en la escena conocida, donde existe la imagen limpia.

## Límites

- Se analiza el [encuadre](fotografias.md#encuadre) elegido con lados potencia de dos, hasta 256. Lo exige la FFT y
  acota el tiempo de cada iteración.
- Con λ grande Gauss–Seidel puede agotar el máximo. El resumen lo indica.
- La membrana suaviza igual el ruido y los bordes. La [15C](bordes-conservados.md) trata ese caso.
- Aquí no se encadena el resultado. La solución de imagen completa se puede usar como
  entrada desde [9E](laboratorio-9e.md).

```sh
python -B -m unittest discover -s tests -p 'test_regularization*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
