# Etapa 1B · De la matriz RGB al texto PPM

La práctica cubre los apartados 1.1 a 1.2.2 de los
[apuntes de Félix Calderón](temario.md). La [matriz de seguimiento](trazabilidad-calderon.md)
identifica cada comprobación. Necesitas el visor PyQt6 del proyecto y una
imagen RGB. Puedes usar Lena local o **Generar patrón → Ondas RGB**.

## A. Tomar una muestra de la imagen

1. Abre **Lena** y elige una coordenada del **Inspector de píxel**.
   En una imagen de 512 × 512, prueba X = 256 e Y = 256.
2. Pulsa **Matriz RGB y PPM…**. La imagen de la izquierda es el original.
   A la derecha se muestran hasta tres columnas y dos filas. Selecciona
   una celda para encontrar su tripleta resaltada en el texto P3.
3. Cambia solo G. Comprueba el color, el promedio y el texto. **Restaurar**
   recupera la muestra completa. Un clic en la imagen toma otra muestra y
   descarta la edición anterior. **Volver** conserva el original y la cadena.
4. Activa **Seis colores** para repetir el experimento con valores conocidos.
   Si el archivo de entrada tiene un solo plano gris, abre una imagen RGB
   para habilitar el botón. La vista **Gris** de un original RGB conserva
   el acceso a las tripletas originales.

Las coordenadas empiezan en cero. La posición (x, y) corresponde a
`A[y, x]`. Para una muestra de esquina superior izquierda (x₀, y₀), la
celda [i, j] se toma de `A[y₀+i, x₀+j]`. En el ejemplo central el origen es
(255, 255), así que [1, 1] corresponde al píxel (256, 256). En los bordes se
desplaza la ventana para que quepa. Si hay menos de tres columnas o dos
filas se usan solo las existentes.

Una matriz RGB de H filas y W columnas contiene H × W tripletas. Con
`uint8` ocupa 3HW bytes de muestras. Una de 700 × 525 contiene 367 500
píxeles y requiere 1 102 500 bytes de muestras RGB. Un solo plano gris
requiere 367 500 bytes. La cabecera de un archivo, el relleno de una fila
en pantalla y el coste de los objetos en memoria se cuentan por separado.

## B. Leer las seis tripletas

Selecciona **Seis colores**. El siguiente ejemplo sintético añade comentarios
al texto de la muestra. Guárdalo como texto ASCII en `seis.ppm` fuera del
repositorio y ábrelo con **Abrir imagen**. También puedes usar **Copiar P3**
para obtener la versión sin comentarios.

```text
P3
# columnas y filas
3 2
# maximo por canal
255
255 0 0 0 255 0 0 0 255
0 0 0 128 128 128 255 255 255
```

La [especificación PPM de Netpbm](https://netpbm.sourceforge.net/doc/ppm.html)
describe la variante de texto P3. Después de la firma se leen ancho, alto
y máximo M. Siguen los enteros R, G y B de izquierda a derecha y de arriba
abajo. Importa el orden de los números. Los saltos de línea del ejemplo
facilitan ver las filas. El lector ignora los comentarios iniciados por
`#` hasta el final de la línea.

| Índice [fila, columna] | RGB | Gris |
| --- | --- | ---: |
| [0, 0] | 255, 0, 0 | 85 |
| [0, 1] | 0, 255, 0 | 85 |
| [0, 2] | 0, 0, 255 | 85 |
| [1, 0] | 0, 0, 0 | 0 |
| [1, 1] | 128, 128, 128 | 128 |
| [1, 2] | 255, 255, 255 | 255 |

Para la fila i y la columna j, la primera muestra del píxel ocupa la
posición 3(iW+j) en la secuencia de datos contando desde cero. En [1, 1]
es 12. El arreglo necesita 18 bytes. Su versión P3 canónica ocupa 65 bytes
con espacios simples y saltos LF, incluido el último. El tamaño puede cambiar
al editar un número aunque las dimensiones permanezcan fijas.

La conversión a 8 bits es `(255 * v + M // 2) // M`. Con M = 2, la tripleta
(0, 1, 2) se convierte en (0, 128, 255). Se redondea al entero más cercano
con los medios hacia arriba. El visor normaliza los valores de código sin
transformar la gamma. El P3 mostrado representa la matriz de 8 bits con
M = 255. Los comentarios y la precisión superior originales se pierden.

El lector acepta una imagen P3 ASCII de hasta 16 millones de píxeles y
256 MiB de texto. Admite campos de hasta 32 bytes, M entre 1 y 65535 y
muestras de 0 a M. Rechaza P6 binario. Quita el último número del ejemplo
y vuelve a abrirlo. Debe indicar datos incompletos y conservar la imagen
anterior. Añade ahora una muestra extra al ejemplo completo y comprueba
que también se rechaza.

## C. Verificar el visor y los canales

La equivalencia con el ejemplo Java del apartado 1.1.4 se establece por
la operación observable de mostrar una matriz y consultar sus píxeles.
Aquí la ventana PyQt6 usa una QImage RGB888 con memoria independiente.
Con **1:1** y cinco pulsaciones de **+** se llega a 32×. Haz clic en el
centro de cada bloque de `seis.ppm`. Los seis colores y las coordenadas
deben coincidir con la tabla. La [prueba de interfaz](../tests/test_representation_window.py)
simula esos clics sobre el visor.

Abre **Comparar RGB** y contrasta la recomposición con el original.
Al extraer un canal k se obtiene `Cₖ[i,j] = A[i,j,k]`. Al reunir en orden
R, G, B se recuperan todas las tripletas. En cambio, **Gris** calcula
`(R + G + B + 1) // 3`. Tanto (255, 0, 0) como (30, 90, 135) dan 85.
El promedio conserva un gris neutro (v, v, v). El experimento muestra
por qué el gris pierde información de color.

## D. Comparar un punto y una ventana

Con Lena local abre **Experimentos → Gris → Aplicar** y pulsa **Usar
resultado como entrada**. Activa **Histogramas**. Prueba las dos operaciones
de intensidad sobre esa misma entrada, sin promover sus resultados.

- **Rango 10–50** calcula 10 + 40v/255. Los extremos 0 y 255 dan 10 y 50.
- **Sigmoide** calcula 255 / (1 + exp(−β(2v/255−1))). Con β = 100 se
  obtienen 103 y 152 para 127 y 128. El punto medio continuo es 127,5.
  Con β = 0 todos los valores dan 127,5 antes de redondear a 128.

Cambia a **Vecindades → Media**, tamaño 3 × 3 y borde de ceros. Compara
el resultado con la suma visible en **Ver cálculo** dividida entre nueve.
Cada salida puntual depende del valor de entrada en esa posición. La media
también consulta sus ocho vecinos. **Restablecer** vuelve al original RGB.

Para aislar el efecto, parte de una matriz gris 5 × 5 de ceros con un
impulso de 180 en el centro. La media reparte 180/9 = 20 en el cuadrado
central de 3 × 3. La sigmoide con β = 10 da 251 solo en el centro.
Si se aplica primero la sigmoide y después la media, se obtienen nueve
valores de 28 al redondear 251/9. En el orden inverso queda todo en cero.
La [prueba de operadores](../tests/test_representation.py) ejecuta ambos
órdenes con cuantización después de cada etapa.

## Repetir las comprobaciones

Desde la raíz, con el entorno del [README](../README.md) activo, ejecuta

```sh
QT_QPA_PLATFORM=offscreen python -B -m unittest -v tests.test_ppm tests.test_rgb_patch tests.test_representation tests.test_representation_window tests.test_intensity
python -B -m validation.reference
```

Para repetir el recorrido con la referencia local de 512 × 512 añade
`--lena` al segundo comando. El recorrido compara las seis tripletas
antes y después de interpretar el texto, comprueba la restauración y
repite las prácticas de intensidad y vecindades. Los ensayos públicos
usan matrices sintéticas.
