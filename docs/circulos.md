# Etapa 14D · Círculos con la transformada de Hough

Abre **Lena → Visión II → Puntos y líneas → Bordes 14B… → Círculos 14D…** y
elige **Círculos conocidos**. Pulsa sobre un contorno. En el acumulador aparece una circunferencia azul con los
centros que votaría ese píxel. ¿Por qué pasa por la cruz amarilla?

En [14C](rectas.md) un borde votaba por rectas. Aquí vota por centros. Si se conoce
el radio basta un plano de votos. Si no se conoce hace falta un plano por radio.

Los apuntes de Calderón no incluyen este método. La práctica cierra la
[unidad 1 de Visión II](temario.md#hough-en-la-primera-unidad).

## Cuatro experimentos

La escena tiene cinco discos, dos de ellos solapados y otro cortado por el marco,
un anillo y un cuadrado. Son siete circunferencias. Pon **Ruido σ** en 10, **σ** en
1 y **Umbral alto** en 12.

1. **Radio fijo.** Elige **Fijo** con 30 px. Solo aparece el disco de ese radio, en
   (52, 56). Con 33 px no aparece ninguno.
2. **Radio variable.** Elige **Variable** de 10 a 40. Se hallan las siete, sin
   sobrantes y con un error medio de 0,03 px en centro y radio. Los votos pasan de
   28 146 con el radio de 30 px a 683 805.
3. **Contornos incompletos.** El disco cortado conserva el 61 % del arco y un apoyo
   del 58 %. Con **Arco mín.** al 70 % desaparece. Vuelve al 40 %.
4. **Falsos centros.** Pon **Apoyo mín.** en 25 % y **Arco mín.** en 0 %. Sobra una
   circunferencia. Con **Todo el círculo** sobran siete. Un arco mínimo del 40 %
   elimina la primera.

## El modelo

```text
(x − a)² + (y − b)² = r²
```

Con r fijo, los centros posibles de un borde (x, y) forman otra circunferencia de
radio r alrededor de él. Las de los bordes de un mismo círculo se cortan en su
centro.

- **Votar.** Un borde vota por los centros enteros cuya distancia redonda a r. Cada
  centro corresponde a un solo radio y recibe un voto como máximo por borde.
- **Gradiente.** El centro está en la dirección del gradiente, hacia un lado o hacia
  el otro según el objeto sea claro u oscuro. **Gradiente ± 10°** vota solo en esos
  dos arcos. La dirección se redondea al grado.
- **Memoria.** El acumulador ocupa alto × ancho × radios. Se admiten hasta 64 radios.

## Elegir centros

Un círculo grande tiene más bordes que uno pequeño. Para compararlos se divide entre
la longitud del contorno.

```text
apoyo = votos / 2πr
```

El contorno digital tiene escalones y el apoyo puede superar el 100 %. Las celdas con
apoyo suficiente se recorren de mayor a menor. Una se descarta si la distancia entre
centros más la diferencia de radios respecto a una aceptada no supera la separación.
Así se conservan las dos circunferencias del anillo, con el mismo centro. En un empate
queda el menor radio, la primera fila y la primera columna.

## Ajuste y arco

Los bordes a 1,5 px o menos, con el gradiente hacia el centro, refinan el resultado.
Con u y v medidos desde el centroide de esos n bordes se resuelve

```text
[Suu Suv] [uc]     [Suuu + Suvv]
[Suv Svv] [vc] = ½ [Svvv + Suuv]        r² = uc² + vc² + (Suu + Svv) / n
```

Suu es la suma de u² y las demás siguen la misma regla. El arco cubierto es la fracción
de 36 sectores de 10° que contiene algún borde. Un apoyo alto con poco arco suele venir
de otra figura.

## Caso comprobable a mano

Toma una imagen de 11 × 11 con bordes en (2, 5), (8, 5), (5, 2) y (5, 8).

Con r = 3 votan los desplazamientos con 6,25 ≤ dx² + dy² < 12,25. Son 16, cuatro con
suma 8, cuatro con 9 y ocho con 10. A cada borde se le quedan tres fuera de la imagen,
así que hay 4 × 13 = 52 votos. El centro (5, 5) dista 3 de los cuatro bordes y recibe
cuatro. Con r = 2 y r = 4 no recibe ninguno.

En el ajuste el centroide es (5, 5), Suu = Svv = 18 y las demás sumas son 0. Queda
r² = 36/4 y r = 3. La [prueba](../tests/test_hough_circles.py) comprueba estos valores.

## Límites

- Los centros deben estar dentro de la imagen. Un disco con el centro fuera no se halla.
- Los radios votados son enteros. El ajuste recupera la fracción.
- El apoyo mínimo descarta arcos cortos. Un valor bajo admite coincidencias.
- Una elipse, como un círculo visto en perspectiva, reparte sus votos.
- **Todo el círculo** recorre unas nueve veces más centros y tarda más en imágenes con
  muchos bordes.
- La salida es una lista y no se encadena como imagen. Si un eje supera 512 píxeles se
  analiza lo que indique el [encuadre](fotografias.md#encuadre).

```sh
python -B -m unittest discover -s tests -p 'test_*circles*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
