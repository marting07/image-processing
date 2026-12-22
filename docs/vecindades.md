# Etapa 4 · Vecindades

¿Qué cambia al dar más peso a los vecinos del centro? La figura 1.7 del
apartado 1.2.2 de los [apuntes de Félix Calderón](temario.md) ilustra el
efecto de la media sobre Lena. En esta práctica comparamos ese promedio con
un filtro binomial del mismo tamaño.

## Comparar con Lena

1. Inicia el laboratorio con la [muestra local](../README.md). En el visor
   elige un detalle del sombrero o de los ojos. Abre **Experimentos → Vecindades**.
2. Selecciona **Media**, ventana **9 × 9** y borde **Réplica**. Pulsa **Aplicar**.
   Amplía la imagen con la rueda. Cuando haya espacio suficiente, el recuadro
   verde de la entrada marcará los 81 píxeles que intervienen en la salida.
3. Elige **Binomial** y vuelve a aplicar. La ventana y el borde se conservan.
   Busca qué detalles siguen siendo visibles. **Histogramas** permite comparar
   las frecuencias de entrada y salida por canal.
4. Pulsa **Ver cálculo**. Cambia de **Valores** a **Pesos** y **Productos**.
   La fila inferior muestra la suma de productos, el divisor y el valor final.
   Los índices de la matriz se leen como `[y, x]`. Las filas indican y y las
   columnas indican x. Pasa el puntero por una celda para ver su origen y su
   multiplicación.
5. Selecciona la esquina superior izquierda y compara los tres bordes.
   El cuadro de cálculo marca en ámbar las posiciones exteriores.
6. Para medir el efecto de un segundo filtrado pulsa **Usar resultado como
   entrada** y vuelve a aplicar. **Restablecer** recupera el original. Para
   explorar la misma práctica en gris, aplica primero **Intensidad → Gris**
   y usa ese resultado como entrada.

## Cálculo por canal

Una ventana de radio `r` tiene lado impar `n = 2r + 1`. En esta etapa se
admiten los ocho tamaños de 1 × 1 a 15 × 15. Con 1 × 1 se obtiene la identidad.
Para un vector de coeficientes enteros `a` de longitud `n`, se calcula cada
peso bidimensional como `w[i,j] = a[i] × a[j]`. Para cada canal, con ambos
índices de 0 a `n − 1`, el resultado antes de redondear es

```text
                  Σᵢ Σⱼ w[i,j] × entrada[y + i − r, x + j − r]
salida[y,x] =  ─────────────────────────────────────────────────
                              (Σᵢ a[i])²
```

**Media** usa un vector de unos. Cada muestra de una ventana de 3 × 3
contribuye con 1/9. **Binomial** usa la fila `n − 1` del triángulo de Pascal.
Para 3 × 3 el vector es `[1, 2, 1]`, el divisor es 16 y la matriz de pesos es

```text
1  2  1
2  4  2
1  2  1
```

Con **Generar patrón → Impulso** de 5 × 5, solo el centro vale 180.
La media de 3 × 3 deja nueve muestras de 20. El filtro binomial da 45
en el centro, 23 en sus cuatro vecinos horizontales y verticales y 11 en
las cuatro diagonales. El motor acumula con enteros de Python y redondea
una sola vez, con los medios hacia arriba. Así, `360 / 16 = 22,5` da 23.

## Bordes

Para una fila `[A, B, C]`, las dos posiciones exteriores de cada lado se
obtienen así. La misma regla se aplica por separado en las filas y columnas.

| Modo | Izquierda | Fila | Derecha | Esquina con media de 3 × 3 en una imagen de 5 × 5 constante de 90 |
| --- | --- | --- | --- | ---: |
| Ceros | 0, 0 | A, B, C | 0, 0 | 40 |
| Réplica | A, A | A, B, C | C, C | 90 |
| Reflexión | C, B | A, B, C | B, A | 90 |

Con ceros, cuatro muestras válidas aportan `4 × 90` y el divisor sigue
siendo 9. La reflexión evita repetir el extremo. Si solo existe una columna
o fila, la reflexión reutiliza su única posición.

## Verificación

La vista previa espacia los centros de salida cuando el lado mayor supera
640 píxeles. Cada centro conserva sus vecinos contiguos de la entrada
completa, incluso si algunos quedan fuera de la cuadrícula visible.
**Aplicar** evalúa todos los centros. Con el mismo ajuste, los valores
de la vista previa coinciden exactamente con las posiciones correspondientes
de la salida completa.

Las [pruebas del motor](../tests/test_neighborhood.py) comparan las dos
pasadas con una suma bidimensional directa. Las pruebas de [desglose](../tests/test_neighborhood_detail.py)
y [ventana](../tests/test_neighborhood_window.py) comprueban el cálculo por
píxel, la selección, los bordes, la cancelación y el encadenamiento.
