# Etapa 19B · Figuras desconocidas

Abre **Lena → Visión II → Reconocer figuras → Desconocidas 19B…** y elige **Figuras conocidas**. La hoja
añade anillos, cruces, semicírculos, letras L, hexágonos y rombos, que nunca se entrenaron. ¿Puede el
método responder que no los conoce?

En la [19A](figuras.md) toda figura recibía una de las seis clases. Es la segunda entrega de la
[etapa 19](figuras.md#entregas-de-la-etapa).

## Seis experimentos

Deja ruido 10, giro ± 45°, tamaño ± 30 %, **Con la caja mínima**, tres vecinos y **Perder hasta** 5 %.

1. **Rechazar.** Con vecinos se rechazan 65 de las 72 desconocidas y se nombran bien 68 de las 72
   conocidas. Los siete fallos son hexágonos que pasan por círculos.
2. **Lo que no se mide.** Elige **Las tres de 19A**. Solo se rechazan 36. Todos los semicírculos, los
   hexágonos y los rombos se aceptan. Para esas medidas un rombo es igual que un rectángulo.
3. **El umbral no basta.** Sigue con las tres medidas y sube **Perder hasta** a 20 %. Se rechazan 42
   desconocidas, pero solo 55 conocidas quedan bien. Falta información y mover el umbral no la crea.
4. **Dos errores opuestos.** Vuelve a la caja mínima y sube **Perder hasta** a 20 %. Se rechazan 69
   desconocidas y las conocidas bien nombradas bajan a 61. La gráfica muestra los dos errores.
5. **Centro o vecinos.** El centro más cercano nombra bien 65 y rechaza 61. Las elipses y los rectángulos
   tienen proporciones distintas y quedan lejos de la media de su clase.
6. **Número de vecinos.** Con un vecino se nombran bien 69 y con nueve, 61. Hay 12 muestras por clase,
   de solo cuatro figuras base, y con nueve vecinos entran muestras lejanas.

## La caja mínima

La medida nueva divide el área de la envolvente convexa entre la del menor rectángulo que la contiene,
en cualquier orientación. No depende del giro.

| Figura | Caja mínima |
| --- | --- |
| Rectángulo y cuadrado | 1 |
| Círculo, elipse y semicírculo | π/4 = 0,785 |
| Hexágono | 0,75 |
| Triángulo | 0,5 |
| Rombo de diagonales p ≥ q | (1 + (q/p)²) / 2 |

Uno de los lados del menor rectángulo descansa sobre un lado de la envolvente, como demostraron
[Freeman y Shapira (1975)](https://doi.org/10.1145/360881.360919). Basta probar cada lado. El semicírculo
se separa de la elipse por su relleno, 0,946 frente a 1, y del rectángulo por la caja mínima.

## Vecinos más cercanos

Con la distancia de la 19A, se buscan las k muestras de entrenamiento más próximas. La clase con más
votos gana y un empate se resuelve por la menor distancia media. Para decidir si se acepta se usa la
distancia media a las k muestras.

El centro resume cada clase con un punto. Los vecinos conservan la forma del grupo, a cambio de comparar
con todas las muestras.

## El umbral

Una figura se acepta si su distancia no supera el umbral. Hay dos errores posibles.

- **Conocida rechazada.** Baja al subir el umbral.
- **Desconocida aceptada.** Sube al subir el umbral.

El umbral es el menor que rechaza como mucho la fracción elegida de la **validación**. Esa parte solo tiene
figuras conocidas, así que el método nunca ve una desconocida. En la prueba la fracción perdida puede ser
otra. Con 5 % se perdieron 4 de 72, un 5,6 %.

## Caso comprobable a mano

**Vecinos.** Las muestras de A están en 0 y 1, y las de B en 4, 5 y 6. Una figura en 2 está a 2, 1, 2, 3 y 4.

- Con k = 1 gana A, a distancia 1.
- Con k = 3 votan 1, 0 y 4. Gana A con dos votos y la distancia media es 5/3.
- Con k = 5 gana B con tres votos, aunque está más lejos.

**Umbral.** Con distancias 1, 2, 3, 4 y 10 y una pérdida de 20 %, el umbral es 4 y solo queda fuera el 10.

**Rombo.** Sus vértices son (±2, 0) y (0, ±1), y su área es 4. Apoyado en un lado, el rectángulo mide 8/√5 por
4/√5, con área 32/5. La caja mínima vale 5/8.

La [prueba](../tests/test_unknown_shapes.py) comprueba los tres casos.

## Tus propias imágenes

Con **Imagen** las figuras rechazadas quedan en gris. El umbral viene de las figuras sintéticas y puede
resultar estricto con un dibujo a mano o una foto.

## Límites

- Una figura desconocida solo se rechaza si alguna medida la distingue. El hexágono y el círculo siguen
  muy cerca.
- Con ruido 30 se rechazan 31 de las 72 desconocidas. Los contornos rotos alejan también a las conocidas y
  el umbral sube.
- Cada resultado cuenta 72 figuras de 24 figuras base, así que una diferencia de dos o tres no dice mucho.

```sh
python -B -m unittest discover -s tests -p 'test_unknown_shapes*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
