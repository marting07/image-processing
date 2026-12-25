# Etapa 16B · Flujo de Horn multiescala

Abre **Lena → Visión II → Flujo de Horn → Multiescala 16B…**. El segundo fotograma se
desplaza (8, −5) píxeles y gira 2°. En la [16A](flujo-horn.md) un movimiento así ya no se
recuperaba. ¿Qué cambia si primero se mira la imagen a un cuarto de su tamaño?

La ecuación de brillo solo vale para movimientos pequeños. Al reducir la imagen a la mitad el
movimiento también se reduce a la mitad. Se resuelve primero la imagen más pequeña y cada
nivel corrige lo que dejó el anterior. Es la estrategia descrita por
[Meinhardt-Llopis, Sánchez y Kondermann (2013)](https://www.ipol.im/pub/art/2013/20/).

Con esta práctica termina la [unidad 3 de Visión II](flujo-horn.md#entregas-de-la-etapa).

## Cinco experimentos

Elige **Escena conocida** con **Ruido σ** en 0. Deja Δx = 8, Δy = −5, giro 2°, tres niveles,
dos pasadas, α = 10 y suavizado previo 2. Con el campo nulo el error medio es 9,589 px.

1. **Tres niveles.** El error final es 0,395 px. La gráfica muestra que casi toda la mejora
   ocurre en el nivel 2, con imágenes de 48 × 48.
2. **Un nivel.** El error queda en 3,352 px y el cálculo tarda más, porque todas las
   iteraciones se hacen sobre la imagen completa. Con dos niveles es 0,657 px.
3. **Pasadas.** Con tres niveles y una pasada el error es 0,385 px. Con cuatro es 0,406 px.
   Repetir ajusta mejor la energía, no necesariamente el movimiento real.
4. **Movimiento de 16A.** Pon (4, −2) sin giro. El error es 0,077 px. En 16A fue 1,860 px,
   con un recorte un poco mayor.
5. **Más lejos.** Con (12, −12) y giro 3° tres niveles dejan 0,675 px y cuatro, 0,625 px. En
   el experimento 1, en cambio, el cuarto nivel sube el error a 0,446 px.

Con ruido σ = 5 y los valores iniciales el error es 0,414 px.

## Tus propios fotogramas

**Abrir dos fotogramas…** funciona como en 16A y conserva el par al pasar de una práctica a la
otra. El tercer panel muestra el segundo fotograma llevado al primero. Si el campo es correcto
coincide con el primer fotograma. La gráfica mide el RMSE de brillo antes de empezar y en las
pasadas del nivel 0.

## Linealizar alrededor del campo actual

Con un campo w₀ ya estimado se lee I₂ en p + w₀(p) con interpolación bilineal. Lo que falta
por explicar es pequeño y admite de nuevo la aproximación lineal.

```text
I₂(p + w₀) + ∇I · (w − w₀) − I₁(p) ≈ 0
∇I · w + It = 0        con It = I₂(p + w₀) − I₁(p) − ∇I · w₀
```

Queda la misma ecuación de 16A con otro It, así que se resuelve el mismo sistema. La suavidad
se aplica al campo total w y no solo a la corrección. El gradiente conjugado empieza en w₀.

Donde p + w₀ sale del cuadro no hay dato. Se anulan Ix, Iy e It y el vector sale de los
vecinos, igual que en los [datos incompletos](incompletos.md).

## De un nivel al siguiente

1. La [pirámide](../image_processing/operations/pyramid.py) filtra con [1, 4, 6, 4, 1] / 16 y
   conserva los píxeles pares. Se detiene si un eje mide menos de 32.
2. En el nivel más grueso el campo empieza en cero.
3. Tras las pasadas de un nivel, el campo se lee en (x/2, y/2) y sus vectores se duplican.

El suavizado previo se aplica en cada nivel.

## Caso comprobable a mano

Toma una rampa I₁(x) = 10x que avanza 2 píxeles, I₂(x) = 10x − 20, con w₀ = 1.

- I₂(x + 1) − I₁(x) = 10x − 10 − 10x = −10.
- Con Ix = 10, It = −10 − 10 · 1 = −20.
- La ecuación 10 w − 20 = 0 da w = 2, el movimiento completo.

Para ampliar, un campo de dos píxeles u = (1, 2) pasa a cuatro. Se lee en 0, 0,5, 1 y 1,5 y se
duplica, con el último valor repetido fuera del borde. Resulta (2, 3, 4, 4). La
[prueba](../tests/test_multiscale_flow.py) comprueba los dos casos.

## Medidas

- **Error medio.** En cada pasada compara el campo del nivel, multiplicado por 2 elevado al
  nivel, con el movimiento conocido en los píxeles que ese nivel representa. Solo cuentan los
  destinos dentro del cuadro. Por eso dos niveles no se miden sobre los mismos píxeles.
- **RMSE de brillo.** Compara I₂(p + w) con I₁(p). Puede ser pequeño con un campo incorrecto si
  la imagen es lisa o repite un patrón.

## Límites

- Un objeto pequeño y rápido puede desaparecer en los niveles gruesos. Los niveles finos ya no
  lo recuperan.
- La suavidad sigue mezclando los movimientos a ambos lados de un contorno.
- No se detectan las oclusiones.
- La simulación recorta 32 píxeles por lado y deja hasta 192 × 192. El desplazamiento se limita
  a 12 px y el giro a 3°. El resultado no se encadena.

```sh
python -B -m unittest discover -s tests -p 'test_multiscale_flow*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
