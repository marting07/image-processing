# Muestreo y aliasing · Etapa 8C

¿Puedes distinguir un tono de 7,5 Hz de uno de 5 Hz si observas solo
12,5 muestras por segundo? En **Fourier → Muestreo 8C…** puedes ver dos
curvas distintas que pasan por los mismos puntos. En una imagen ocurre
algo parecido cuando el detalle fino se confunde con frecuencias bajas.

## Comparar una imagen

Abre [Ondas RGB o tu copia local de Lena](../README.md#ejecutar-el-laboratorio)
a 512 × 512. Pulsa **Fourier** y espera a que termine el cálculo.
El botón **Muestreo 8C…** usa el plano gris activo. Para comparar un
canal de color selecciónalo en Fourier y vuelve a pulsar **Calcular**.

1. Elige **Diezmado de imagen**. Compara las dos vistas inferiores con
   M = 2, 4 y 8. La izquierda conserva un píxel de cada M en ambos ejes.
   La derecha primero suprime las frecuencias que se confundirían al
   espaciar la rejilla. Busca cambios cerca de contornos y texturas finas.
2. Prueba un recorte de 128 × 128, M = 4 y desfases 0 y 3. Pulsa el plano
   de la izquierda para mover el recorte. El marco se desplaza hacia dentro
   si alcanza un borde. Pulsa una salida para leer sus dos niveles y la
   posición correspondiente de entrada. En la entrada se elige el nodo
   retenido más cercano. Las coordenadas son locales a la región de Fourier.
3. En **Espectro de la fila** selecciona el centro. En una imagen de
   512 × 512 la fila 256 aporta las columnas 192 a 319. Con M = 4 el nuevo
   límite es 16 ciclos por tramo. Pulsa la misma frecuencia en ambas DFT.
   Cada magnitud está dividida por su longitud. La continua se informa
   aparte. Las frecuencias por encima del límite carecen de casilla
   correspondiente en el gráfico inferior.
4. En **Reconstrucción de la fila** compara radios 4, 8, 32 y 64.
   Los aros marcan las posiciones retenidas. Solo se calcula el RMSE
   sobre los píxeles omitidos. El perfil es un experimento 1D independiente
   del recorte 2D. Se usa la fila indicada y un tramo de hasta 128 muestras.

### De la rejilla al error

En un plano H × W la salida directa lee
`g[y,x] = f[My+d,Mx+d]` con 0 ≤ d < M. Bajo extensión periódica,
el [prefiltro](../image_processing/operations/decimation.py) usa la FFT
manual en orden natural. Con índices firmados v y u conserva únicamente

```text
2 M |u| < W    y    2 M |v| < H.
```

Es una banda rectangular, separable por ejes. Se excluye la frontera
del nuevo Nyquist por la ambigüedad de fase. Tras la inversa se extraen
los mismos nodos que en la toma directa. El límite abrupto puede generar
oscilaciones y la extensión periódica puede unir bordes dispares.

El mapa superior derecho muestra cuatro veces la diferencia absoluta
entre las dos salidas. Solo las vistas redondean y saturan a 0…255.
La diferencia RMS es la raíz del promedio de las diferencias al cuadrado
antes de redondear. Mide el cambio introducido por el prefiltro. Para
medir error de reconstrucción se necesita una referencia, como la fila
original de la práctica 1D.

**Control sintético.** En un tablero de 16 × 16 con intensidad
`200 ((x+y) mod 2)`, M = 4 y d = 1, todas las posiciones retenidas tienen
paridad par. La salida directa se vuelve negra. La media de 100 sobrevive
al prefiltro y el tono alternante se elimina. Las dos salidas miden 4 × 4,
la diferencia RMS es 100 y el mapa ×4 se satura en 255.
[Las pruebas](../tests/test_decimation.py) contrastan también un plano
rectangular contra dos cálculos 1D para los 14 pares de factor y desfase.

## Repetir los ejemplos de Calderón

| Práctica | Control | Qué observar |
| --- | --- | --- |
| [Nyquist y fase](discreto-8c.md#s591) | Cambia T de 6/150 a 10/150 y 12/150 s. En el límite prueba π/2. | El coseno de 7,5 Hz pasa de dos líneas a una, puede desaparecer y, por debajo, comparte muestras con otro de 5 Hz. |
| [Tren discreto](discreto-8c.md#s592) | Periodo 6 en N = 150. | La DFT sin normalizar tiene seis picos de módulo 25 separados por 25 casillas. |
| [Líneas y peine continuo](replicas-8c.md#s5101) | Cambia la tasa de 12 a 24 muestras/s. | La serie conserva los pesos de sus armónicos. El peine de área unitaria duplica separación y peso. |
| [Réplicas y solapamiento](replicas-8c.md#s5103) | B = 8 Hz y tasas 24, 16 y 12 Hz. | Las copias se separan, se tocan y se solapan en 4 Hz. En 6 Hz el último caso da 0,5 frente a 0,25 en la base. |
| [Interpolación sinc](sinc-8c.md#s5105) | Para T = 5/128 s compara la ventana centrada de radio 384 y el código impreso. | En t/T = 1,5 las dos sumas usan 768 términos con extremos diferentes. La ventana fija reproduce la tabla a seis decimales. |

La gráfica de sinc toma 16 subdivisiones por intervalo durante ocho
intervalos y muestra el máximo error entre nodos de esa rejilla. La guía
de [reconstrucción](sinc-8c.md) mide además el RMSE en los 128 puntos
medios del periodo. Los dos indicadores describen conjuntos distintos.

## Controles reproducibles

Desde la raíz del proyecto con el entorno activo, ejecuta

```sh
python -B -m unittest tests.test_sampling tests.test_decimation tests.test_replicas tests.test_sinc tests.test_sampling_window -v
python -B -m validation.reference
```

El [recorrido](../validation/reference.py) usa Ondas RGB. La opción
`--lena` requiere la copia privada. Mantén imágenes, capturas y mediciones
de esa copia fuera de Git. El visor admite recortes cuadrados de lado
potencia de dos entre 16 y 512. Si el plano es menor, siguen disponibles
los cinco temas sintéticos. Volver a Fourier conserva el análisis y la
entrada activa. Ningún mapa reducido se encadena como resultado completo.
