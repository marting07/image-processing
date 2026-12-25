# Etapa 16A · Flujo óptico denso de Horn

Abre **Lena → Visión II → Flujo de Horn** (Ctrl+J). El laboratorio simula un segundo
fotograma desplazado (1, −0,5) píxeles y calcula un vector para cada píxel. Pulsa sobre una
zona lisa. ¿De dónde sale su vector si ahí el brillo no cambia?

[Lucas–Kanade](flujo-optico.md) resuelve una ventana por centro y descarta las que no tienen
textura. Aquí se resuelven todos los píxeles a la vez. Una suavidad como la de la
[membrana](regularizacion.md) lleva la información desde los contornos hacia las zonas lisas.
Es el método de [Horn y Schunck (1981)](https://dspace.mit.edu/handle/1721.1/6337).

## Entregas de la etapa

La etapa 16 desarrolla la unidad 3 de [Visión II](temario.md#visión-computacional-ii).

| Entrega | Tema | Estado |
| --- | --- | --- |
| 16A | Método de Horn en la resolución original | Esta práctica |
| 16B | Extensión multiescala para desplazamientos mayores | [Práctica multiescala](flujo-multiescala.md) |

## Cinco experimentos

Elige **Escena conocida** con **Ruido σ** en 0. Deja Δx = 1, Δy = −0,5, giro 0, suavizado
previo 2, α = 10, gradiente conjugado, tolerancia 1e-3 y máximo 400. Con el campo nulo el
error medio es 1,118 px.

1. **Campo completo.** El error medio queda en 0,121 px en todo el cuadro, también en el
   fondo uniforme.
2. **Método.** Cambia a **Iteración de Horn**. Tras 400 iteraciones el error aún es 0,863 px.
   Con 1000 baja a 0,696 px. El gradiente conjugado terminó en 187.
3. **Suavizado previo.** Con el gradiente conjugado, bájalo a 0. El error sube a 0,813 px
   porque los bordes cambian de golpe en un píxel y la derivada deja de predecir el brillo.
4. **Peso α.** Con α = 2 el error es 1,005 px y con α = 50 baja a 0,073 px. Todo el cuadro
   se traslada igual, y eso favorece un campo casi constante. Vuelve a 10 y prueba un giro
   de 2° sin traslación. El error sube a 1,090 px.
5. **Desplazamiento.** Con (2, −1) el error es 0,348 px y con (4, −2), 1,860 px. La
   [16B](flujo-multiescala.md) trata ese caso con una pirámide.

Con ruido σ = 5 y los valores iniciales el error es 0,654 px. Con α = 40 baja a 0,088 px.

## Tus propios fotogramas

Pulsa **Abrir dos fotogramas…** y elige dos imágenes del mismo tamaño, de al menos 32 px por
lado. Se ordenan por nombre y se usa el centro en gris, de hasta 256 × 256. Sin un campo
conocido se muestran el segundo fotograma y el cambio de brillo que el campo no explica.
Conviene un movimiento de uno o dos píxeles.

## La energía

El brillo de un punto se conserva al moverse, así que Ix u + Iy v + It ≈ 0. Es una ecuación
con dos incógnitas. Solo fija el movimiento en la dirección del gradiente, −It / |∇I|. La
suavidad decide el resto.

```text
E(u, v) = Σ (Ix u + Iy v + It)² + α² Σ [(uᵢ − uⱼ)² + (vᵢ − vⱼ)²]
```

La segunda suma recorre los pares de vecinos horizontales y verticales, con borde libre. α se
mide en niveles de gris. Donde el gradiente es mucho mayor que α manda el brillo. Donde es
mucho menor mandan los vecinos.

Ix e Iy son diferencias centrales de la media de los dos fotogramas e It es su resta. Antes
se suavizan ambos con el binomial [1, 2, 1] / 4 en cada eje, tantas pasadas como se indique.

## Dos formas de resolver

Al anular las derivadas, cada píxel con n vecinos y medias ū y v̄ cumple un sistema de 2 × 2.
Despejado queda la iteración de Horn.

```text
s = (Ix ū + Iy v̄ + It) / (α² n + Ix² + Iy²)
u = ū − Ix s        v = v̄ − Iy s
```

Todos los píxeles usan los valores de la iteración anterior. La información avanza un píxel
por vuelta y por eso tarda en cruzar una zona lisa. Las mismas ecuaciones forman una matriz
simétrica y definida positiva si hay textura en más de una dirección. El
[gradiente conjugado de 15A](regularizacion.md) las resuelve sin construirla.

El artículo original estima las derivadas en cubos de 2 × 2 × 2 y promedia ocho vecinos con
pesos 1/6 y 1/12. Aquí se usan cuatro vecinos para que la energía sea la misma membrana de la
unidad 2.

## Caso comprobable a mano

Toma una fila de dos píxeles con α = 10. En el primero Ix = 10 e It = −10. En el segundo no
hay gradiente ni cambio. Empieza en cero.

- Primera iteración. En el primer píxel s = −10 / (100 + 100) = −0,05 y u = 0,5. En el
  segundo u = 0, la media de su vecino.
- Segunda iteración. El primero se queda en 0,5 y el segundo toma 0,5.
- Tercera iteración. El primero pasa a 0,5 + 10 · 5 / 200 = 0,75.

El límite es u = 1 en ambos. El segundo píxel copia un movimiento que no podía medir. La
energía empieza en 100, vale 25 + 100 · 0,25 = 50 tras la primera iteración y termina en cero.
La [prueba](../tests/test_horn_flow.py) comprueba estos valores con los dos métodos.

## Medidas

- **Error medio.** Distancia entre el vector estimado y el conocido. Solo cuentan los píxeles
  cuyo destino sigue en el cuadro.
- **Con textura.** El mismo error donde el gradiente suavizado mide al menos 4 niveles por
  píxel. Cambiar el suavizado previo cambia también esos píxeles.
- **Color.** El tono da la dirección y el brillo, la rapidez. En la simulación la escala es la
  del campo conocido.

## Límites

- La ecuación de brillo es una aproximación para desplazamientos pequeños.
- La suavidad también cruza el contorno entre dos objetos que se mueven distinto y mezcla sus
  movimientos.
- Los cambios de luz se interpretan como movimiento.
- Un residuo de 1e-3 no asegura el mismo error en las zonas lisas. Con 1e-4 el error medio
  del primer experimento baja de 0,121 a 0,100 px.
- La simulación recorta 16 píxeles por lado para que no entre el exterior. Queda un cuadro de
  hasta 224 × 224. El resultado no se encadena.

```sh
python -B -m unittest discover -s tests -p 'test_horn_flow*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
