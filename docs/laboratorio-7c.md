# Etapa 7C · Correlación y convolución

¿Por qué dan resultados distintos los mismos tres pesos en el mismo
píxel? La práctica permite seguir las muestras que entran en cada suma.
Las [sumas 1D](sumas-1d.md), el [paso a 2D](sumas-2d.md) y la
[respuesta a exponenciales](exponenciales.md) incluyen las derivaciones
de los apartados 4.1 a 4.5 y 4.8 de Calderón.

## Recorrer el perfil de una imagen

1. Abre **Ondas RGB** o la [copia local de Lena](../README.md). Para una
   referencia de 512 × 512, elige (256, 256) y pulsa **Señales → Perfil de
   imagen**. Selecciona **Fila**, **Gris** y **Explorar 7C…**.
2. La práctica toma las intensidades de entrada del perfil 7B. La ventana
   inicial contiene hasta 33 posiciones. En este ejemplo abarca las
   columnas 240…272 y la columna 256 ocupa n = 16. Para mover la ventana
   o cambiar el canal vuelve al perfil. **Tramo completo** usa todas las
   muestras seleccionadas en 7B, hasta 2049, y renumera desde cero.
3. Deja el núcleo asimétrico h = (1, 2, 3). Selecciona n = 16 en la salida
   y alterna entre los dos operadores. Los aros ámbar marcan las muestras
   que entran en la suma. La tabla incluye también los pesos nulos.
   La primera fila usa h[0]. En una columna el recorrido avanza hacia abajo.
4. Elige **Tres pesos editables**. Prueba (2, 1, −1) y recupera las
   contribuciones negativas. No hay normalización, redondeo ni saturación
   de las sumas 1D. **Volver al perfil** conserva el píxel anterior,
   la imagen, el estado del experimento y su último resultado.

| Operador real | Suma en n = 16 | Columnas del ejemplo |
| --- | --- | --- |
| Convolución | x[16] + 2x[15] + 3x[14] | 256, 255, 254 |
| Correlación | x[16] + 2x[17] + 3x[18] | 256, 257, 258 |

Para datos complejos la correlación conjuga la plantilla h. El
[ejemplo de 4.1](sumas-1d.md#s41) verifica el signo de la parte imaginaria.

## Probar los extremos

Mantén el perfil de 33 muestras y el núcleo (1, 2, 3). Selecciona
**Correlación** y compara las tres políticas de borde.

| Soporte | Eje de salida | Valor en n = 32 |
| --- | --- | --- |
| Completo | −2…32 | x[32] |
| Recortado | 0…32 | x[32] |
| Periódico | 0…32 | x[32] + 2x[0] + 3x[1] |

En soporte completo, mueve el deslizador a −1. Aunque la entrada no tiene
esa posición, la suma da 2x[0] + 3x[1]. El símbolo ∅ indica relleno con
cero. Una flecha entre índices muestra la vuelta periódica. La convolución
completa ocupa 0…34. El recorte 1D conserva el origen de la señal.
El editor 2D centra el núcleo, de modo que hay que [ajustar el índice](sumas-2d.md#s43plano)
antes de comparar los dos resultados.

## Encontrar coincidencias

Selecciona **Plantilla repetida**. La práctica usa cinco repeticiones de
(0, 1, 2, 3, 4) y la misma secuencia como plantilla. **Siguiente máximo**
recorre los cinco empates de valor 30. Una plantilla con más energía puede
dar un producto mayor aunque no sea idéntica. La magnitud es una suma sin
normalizar. Con **Impulso**, observa cómo la convolución coloca (1, 2, 3)
desde n = 6 y la correlación coloca (3, 2, 1) desde n = 4.

## Comprobar ganancia y fase

- Con **Exponenciales causales**, elige α = 0.5 y β = 0.25. Las trazas de
  suma directa y fórmula cerrada coinciden. Cambia β a 0.5. La salida
  comienza en 1, 1, 0.75, 0.5 sin dividir entre cero.
- En **Exponencial compleja**, usa **Media** y m = 8. El tono da ocho
  vueltas en 32 muestras. Se mide una ganancia de 1/√2 y una fase de
  −π/4 rad. El error compara la convolución periódica con H(ω)x[n].
  Cambia a m = 16. La media anula el tono alternante y la fase queda
  indefinida. Las gráficas comparten escala vertical para evitar que
  los residuos de redondeo parezcan una oscilación apreciable.

## Ver los nueve productos

En **Experimentos → Convolución y correlación** elige **Relieve**,
**Réplica** y **Aplicar**. Selecciona el mismo píxel con ambos operadores
y abre **Ver cálculo** en el canal rojo. Suma los tres subtotales por fila,
comprueba el signo y añade 128 antes de saturar. El [ejemplo 4.4](sumas-2d.md#s44)
permite repetir la cuenta con una matriz de nueve enteros. Para estudiar
la separación en dos pasadas usa [media y binomial](sumas-2d.md#s45) con
el mismo borde. El panel 2D mantiene el lienzo original y permite encadenar
el resultado completo con la acción explícita habitual.

## Repetir las comprobaciones

Desde el [entorno de validación](validacion.md) ejecuta

```sh
QT_QPA_PLATFORM=offscreen python -B -m unittest tests.test_sequence_filter tests.test_exponential_response tests.test_plane_sums tests.test_sequence_window -v
python -B -m validation.reference
```

El segundo comando recorre las prácticas con Ondas RGB. Añade `--lena`
para usar la fotografía local. El control 7C calcula por separado las
dos sumas en el canal rojo, revisa el borde periódico, los empates y la
respuesta compleja, y confirma que se conserva el resultado de Experimentos.
