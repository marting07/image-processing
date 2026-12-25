# Etapa 17C · Panorámica

Abre **Lena → Visión II → Panorámica** y elige **Escena conocida**. Tres fotos de un mural se unen
en una sola imagen más ancha. ¿Qué parte de la unión resuelve una matriz y qué parte necesita
mover cada píxel?

Una panorámica es un problema de registro con varias fotos. Cada una se alinea con la siguiente y
todas se dibujan en un lienzo común. Aquí se aplican los dos métodos de la unidad. El registro
[proyectivo de la 17A](registro-proyectivo.md) coloca cada foto y el
[no paramétrico de la 17B](registro-no-parametrico.md) corrige lo que queda en las zonas comunes.

Con esta práctica termina la [unidad 4 de Visión II](registro-proyectivo.md#entregas-de-la-etapa).

## Por qué basta una homografía

Si la cámara gira sin desplazarse, dos fotos se relacionan por H = K R K⁻¹, sin que importe la
distancia a los objetos. También basta una homografía si la escena es plana. Si la cámara se
desplaza ante una escena con profundidad, lo cercano se mueve más que lo lejano y ninguna matriz
alinea todo.

## Seis experimentos

Elige **Escena conocida** con **Ruido σ** en 0. Deja tres fotos, zona común 50 %, giro 1°,
exposición 10 %, deformación 1 px, cociente 0,8, tolerancia 3 px y suavizado 4.

1. **Los dos métodos.** El error medio en 120 puntos de control es 1,482 px con 17A y 0,130 px con
   17B. Compara las dos vistas inferiores, que muestran la diferencia en las zonas comunes.
2. **Cámara ideal.** Pon la deformación en 0. El proyectivo baja a 0,013 px. La corrección 17B
   reduce algo el RMSE, pero empeora el error a 0,099 px. Sin una deformación que corregir, el
   campo solo sigue diferencias de brillo.
3. **Parejas falsas.** Vuelve a 1 px. En la primera pareja de fotos se aceptan 72 de 90 parejas de
   puntos. Las líneas rojas unen las descartadas.
4. **Menos zona común.** Con deformación 0 y zona común 20 % quedan 14 y 20 parejas aceptadas. El
   error sigue en 0,014 px, cerca del mínimo de 12 parejas que se exige.
5. **Cinco fotos.** Con deformación 1 px el error es 1,205 px con 17A y 0,112 px con 17B.
6. **Ruido.** Con ruido 20 y tres fotos quedan 1,486 y 0,686 px.

## Pasos

1. **Puntos.** Se toman hasta 300 esquinas por foto. Son máximos del menor valor propio del
   [tensor de estructura](puntos.md).
2. **Descriptor.** Alrededor de cada esquina se leen 7 × 7 muestras separadas tres píxeles, tras un
   suavizado. Se resta la media y se divide entre la norma, así que un cambio de brillo o de
   contraste no lo altera. Es una versión reducida de los parches de
   [Brown, Szeliski y Winder (2005)](https://www.microsoft.com/en-us/research/publication/multi-scale-oriented-patches),
   sin escala ni orientación.
3. **Emparejamiento.** Una pareja se conserva si cada punto es el más parecido del otro y si su
   distancia es menor que 0,8 veces la del segundo candidato.
4. **RANSAC.** Se ajusta una homografía a cuatro parejas al azar y se cuentan las que quedan a 3 px o
   menos. Se repite, se elige la que reúne más y se reajusta con todas ellas. Es el método de
   [Fischler y Bolles (1981)](https://doi.org/10.1145/358669.358692).
5. **Proyectivo 17A.** El registro directo parte de esa homografía y minimiza la diferencia de brillo
   en la zona común.
6. **Lienzo.** Las homografías se encadenan hasta la foto central. Para la foto k anterior a la
   central c, Tₖ = Tₖ₊₁ Hₖ. Para las posteriores, Tₖ₊₁ = Tₖ Hₖ⁻¹.
7. **No paramétrico 17B.** Los demonios estiman el desplazamiento w que queda en cada zona común.
8. **Mezcla.** Cada foto recibe una ganancia que iguala su brillo con el de la central y un peso que
   baja linealmente del centro a los bordes. La ganancia sigue la idea de
   [Brown y Lowe (2007)](https://doi.org/10.1007/s11263-006-0002-3), calculada aquí por parejas
   consecutivas.

## Cuántas muestras necesita RANSAC

Si una fracción ω de las parejas es correcta, un cuarteto es bueno con probabilidad ω⁴. Para acertar
al menos una vez con confianza p hacen falta

```text
N = ln(1 − p) / ln(1 − ω⁴)
```

El número se actualiza cuando aparece un consenso mayor y nunca pasa de 1000.

## Corrección repartida entre las dos fotos

Si solo se moviera una foto, aparecería un corte donde termina la zona común. Con los pesos p₁ y p₂
se reparte el movimiento.

```text
a = p₁ / (p₁ + p₂)
primera foto  → se lee en q − (1 − a) w(q)
segunda foto  → se lee en q + a w(q)
```

En el borde de la primera foto a = 0 y la segunda no se mueve. En el borde de la segunda ocurre lo
contrario. Las dos lecturas distan w y muestran el mismo punto si el campo cambia despacio.

## Caso comprobable a mano

- **Descriptor.** El parche (10, 20, 30, 40) tiene media 25. Queda (−15, −5, 5, 15) / √500. El parche
  (25, 45, 65, 85), con el doble de contraste, da lo mismo.
- **RANSAC.** Con ω = 0,5 y p = 0,99, ω⁴ = 0,0625 y N = 4,605 / 0,0645 = 71,4. Se necesitan 72
  muestras.
- **Reparto.** Toma I₁(x) = 10x e I₂(x) = 10(x − 4), con w = 4. Si a = 1/4, en q = 20 se lee la primera
  en 17 y la segunda en 21. Las dos valen 170.
- **Mezcla.** Una foto de valor 100 y otra de valor 50 con pesos iguales dan 75. Con ganancia 2 en la
  segunda, toda la mezcla vale 100.

La [prueba](../tests/test_panorama.py) comprueba estos valores.

## Cómo se generan las fotos

La escena hace de foto gran angular. Cada foto simula una cámara que gira en el mismo sitio, con un
giro alterno sobre su eje y su propia exposición. La deformación añade a cada foto una onda suave
distinta, que ninguna homografía explica. Los puntos de control se calculan con la cámara conocida y
no se entregan al método. Con **Imagen** se reparte tu imagen de la misma manera.

## Tus propias fotos

**Abrir fotos…** admite de 2 a 7 fotos PNG, JPEG o PPM P3 del mismo tamaño, de hasta 16 megapíxeles.
Se ordenan por nombre, así que el orden debe seguir el recorrido de la cámara. Se respeta la
orientación guardada por el teléfono y cada foto se reduce al lado elegido.

- Gira sobre ti mismo sin caminar y deja la mitad de cada foto en común con la siguiente.
- Un iPhone guarda HEIC por omisión. Exporta las fotos a JPEG antes de abrirlas.
- Si las fotos superan 16 megapíxeles, expórtalas con un tamaño menor.

**Ver** amplía una sola panorámica y **Guardar panorámica…** la escribe en PNG. Se guarda la 17B, salvo
que solo se muestre la proyectiva.

## Límites

- El lienzo es plano. Las fotos se estiran al alejarse de la central y un recorrido muy ancho se
  rechaza. Una proyección cilíndrica lo evitaría.
- El descriptor no gira. Con un giro alterno de 5° funciona. Con 15°, que son 30° entre fotos
  seguidas, no reúne parejas.
- Un patrón repetido o una zona lisa no permite emparejar.
- Un objeto que se mueve entre dos fotos sale doble o deformado.
- Un RMSE menor no asegura una alineación mejor, como muestra el segundo experimento. Con fotos
  propias no hay puntos de control.
- Los errores se acumulan al encadenar fotos. No se ajustan todas a la vez.

```sh
python -B -m unittest discover -s tests -p 'test_panorama*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
