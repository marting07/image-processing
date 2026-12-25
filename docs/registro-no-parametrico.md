# Etapa 17B · Registro no paramétrico

Abre **Lena → Visión II → Registro proyectivo → No paramétrico 17B…**. La referencia es la móvil
deformada por ondas de 6 píxeles. Ninguna matriz de 3 × 3 describe esa deformación. ¿Basta con que
las dos imágenes queden iguales para saber que cada punto está en su sitio?

En la [17A](registro-proyectivo.md) ocho números movían toda la imagen. Aquí cada píxel tiene su
propio desplazamiento, así que una imagen de 192 × 192 tiene 73 728 incógnitas. La suavidad del
campo sustituye a la forma del modelo.

Es la segunda entrega de la [etapa 17](registro-proyectivo.md#entregas-de-la-etapa). La
[17C](panoramica.md) aplica los dos registros a una panorámica.

## Cinco experimentos

Elige **Textura conocida** con **Ruido σ** en 0. Deja amplitud 6, dos ondas, tres niveles, 60
iteraciones, suavizado 4 y α = 10. Sin alinear, el error medio en los 25 puntos de control es
5,664 px.

1. **Tres modelos.** Los demonios dejan 0,061 px y [Horn multiescala](flujo-multiescala.md),
   0,130 px. El modelo afín queda en 4,688 px. Cambia **Ver modelo** y compara las rejillas.
2. **Brillo sin correspondencia.** Cambia a **Escena conocida**. El RMSE baja de 25,53 a 4,69 y las
   figuras casi coinciden, pero el error de control es 2,785 px. Dentro de una figura lisa el
   brillo no dice hacia dónde se movió cada punto.
3. **Suavizado.** Vuelve a la textura. Con una pasada el error medio es 0,044 px, pero el campo se
   pliega en 139 píxeles. Sin suavizado se pliega en 14 528 y el error sube a 8,436 px.
4. **Niveles.** Con un nivel los demonios quedan en 4,275 px y Horn, en 4,467 px.
5. **Límites.** Con ruido 20 el error de los demonios es 0,392 px. Sin ruido y con amplitud 12
   ningún modelo se acerca y Horn se pliega en 1848 píxeles.

## El método de los demonios

[Thirion (1998)](https://inria.hal.science/inria-00615088/en/) alterna un empuje en cada píxel y un
suavizado de todo el campo. Con r = I₁(p) − I₂(p + w) y g = ∇I₁(p),

```text
d = r g / (|g|² + r²)
w ← suavizar(w + d)
```

El empuje sigue el gradiente. El término r² del divisor evita dividir entre cero y limita el paso a
medio píxel, porque r |g| nunca supera la mitad de |g|² + r². Donde no hay gradiente el empuje es
cero y el vector llega solo por el suavizado.

El suavizado aplica [1, 2, 1] / 4 en cada eje tantas pasadas como se indique. n pasadas equivalen
aproximadamente a una gaussiana de varianza n / 2.

[Horn](flujo-horn.md) escribe la suavidad en una energía y resuelve un sistema. Los demonios la
imponen al filtrar. El resultado es parecido con reglas distintas, y por eso los pesos no son
comparables.

## De grueso a fino

Se usa la misma pirámide que en 16B. Al bajar de nivel el campo se interpola y se duplica. Un nivel
termina a las 60 iteraciones o cuando el RMSE mejora menos de un 1 % en cinco.

## Cuándo se pliega un campo

El determinante de p + w(p) mide el cambio local de área.

```text
J = (1 + ∂u/∂x)(1 + ∂v/∂y) − (∂u/∂y)(∂v/∂x)
```

Vale 1 si el área se conserva. Es menor que 1 donde se reduce y mayor donde crece. Si es negativo la
imagen se da la vuelta sobre sí misma y dos puntos distintos llegan al mismo sitio. En una
deformación física eso no debería ocurrir. Las derivadas son diferencias centrales.

## Caso comprobable a mano

Toma la rampa I₁(x) = 10x y la móvil I₂(x) = 10x − 20. El desplazamiento correcto es 2.

- Primer empuje. r = 20 y g = 10, así que d = 200 / (100 + 400) = 0,4.
- Con w = 0,4 la diferencia es r = 16 y d = 160 / (100 + 256) = 0,449.
- Con r = 10 el empuje alcanza su máximo, 100 / 200 = 0,5.

Para el área, el campo u = 0,5x, v = 0 da J = 1,5. El campo u = −2x da J = −1 y pliega la imagen. La
[prueba](../tests/test_demons.py) comprueba estos valores.

## Cómo se genera el par

La móvil es el recorte original. La referencia se forma al leer la imagen en p + w(p), con u de la
forma A sen(2πcy) y v de la forma A sen(2πcx). Así I₂(p + w) = I₁(p) se cumple sin invertir el
campo. Los puntos de control se colocan como en 17A y no se entregan al método.

## Tus propias imágenes

**Abrir dos fotogramas…** funciona como en 17A y conserva el par al pasar de una práctica a la otra.
El método parte de un campo nulo. Si las tomas difieren mucho en giro o perspectiva, conviene
acercarlas antes.

## Límites

- Un RMSE pequeño no asegura la correspondencia. Hacen falta puntos de control u otra referencia.
- Se supone que el brillo de un punto no cambia entre las dos imágenes.
- El suavizado no impide por sí solo que el campo se pliegue.
- Si aparece o desaparece un objeto, el campo se deforma para explicarlo.
- Los tres modelos se calculan a la vez y con más suavizado el cálculo tarda más. El resultado no se
  encadena.

```sh
python -B -m unittest discover -s tests -p 'test_de[mf]*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
