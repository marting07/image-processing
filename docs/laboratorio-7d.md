# Etapa 7D · Suavizado y derivadas espaciales

¿Cuánto cambia la intensidad al dar un paso hacia la derecha o hacia abajo?
Abre **Ondas RGB** o la [copia local de Lena](../README.md) y pulsa
**Derivadas** (Ctrl+D). Los cuatro mapas comparten selección, zoom y
desplazamiento. Arriba se comparan el gris de entrada y su suavizado.
Abajo se elige una pareja de resultados. Pulsa en cualquiera de los mapas
para leer las muestras que corresponden a la misma posición.

## Clasificar los núcleos

En **Explorar núcleos…** compara las sumas y la respuesta a la rampa
$f[n]=n$ en el origen. El índice horizontal es $k$ y el peso multiplica
$f[n-k]$. Pulsa sobre una muestra de la gráfica para ver el valor exacto
con el que se calcula cada producto, mostrado con nueve cifras significativas.

| Núcleo | Suma de pesos | Respuesta a la rampa en 0 | Lectura |
| --- | ---: | ---: | --- |
| Caja, binomial o gaussiana normalizada | 1 | 0 | Conserva las constantes y el nivel de la rampa |
| Primera diferencia central | 0 | 1 | Recupera la pendiente |
| Segunda diferencia central | 0 | 0 | Anula una recta y da 2 sobre $n^2$ |

La [construcción de los pesos](nucleos-7d.md) explica la diferencia
repetida, el origen de cada soporte y la recurrencia de Hermite.
En **Gaussiana y Hermite** compara las muestras continuas y los pesos
ajustados de orden 0, 1 y 2. Prueba radio 1 y σ = 1 para ver por qué
hace falta compensar el truncamiento. El orden 6 en el centro da
$He_6(0)=-15$. Los órdenes 3 a 6 se pueden estudiar en la gráfica 1D.

## Suavizar la entrada

1. Elige **Gaussiana**, radio 3, σ = 1 y **Reflexión**. El soporte es de
   7 × 7 píxeles. Valora el detalle en una zona con textura y en otra lisa.
2. Cambia a **Tras suavizar** y compara con **Caja** y **Binomial** con el
   mismo radio. Recalcula al cambiar parámetros. La interfaz desactiva σ
   para los filtros que no dependen de ella.
3. Vuelve a **Gaussiana**, ahora con σ = 2 y radio 6. El aumento del
   soporte mantiene el alcance de tres desviaciones a cada lado.
   Con Lena, examina el borde del sombrero y las hebras de la pluma.
4. Alterna ceros, réplica y reflexión en una esquina. La extensión de ceros
   atenúa incluso las esquinas de una imagen constante. En el interior,
   comprueba que el filtro separable coincide con la suma bidimensional
   [en los controles de referencia](derivadas-7d.md#experimentos-reproducibles).

## Leer las derivadas

**Centrales en entrada** deriva el plano gris. **Tras suavizar** deriva el
plano superior derecho sin redondear. **De gaussiana** deriva la campana
y aplica los núcleos separables directamente al gris. Elegir caja o
binomial mientras se usaba ese último método activa **Tras suavizar**.
La [derivación en dos dimensiones](derivadas-7d.md) explica las diferencias.

- **Magnitud y ángulo** muestra la longitud del gradiente y la dirección
  de aumento de la intensidad. La flecha indica solo dirección. La rueda
  usa rojo para +x, cian para −x y +90° hacia abajo. La orientación
  indefinida se pinta en negro cuando la magnitud es menor o igual a
  $10^{-10}$. En regiones con poco contraste, lee también la magnitud.
- **Dx y Dy** permite ver el signo. Gris 128 representa cero. Las dos
  componentes comparten la máxima amplitud absoluta $A$ y se muestran
  con $128+127v/A$. La magnitud usa su propia escala $255v/A$.
- **Dxx y Dyy** y **Dxy y laplaciano** comparten otra amplitud. Suma
  las dos segundas derivadas axiales en el inspector para recuperar el
  laplaciano. Con **De gaussiana** obtienes su versión gaussiana (LoG).

Las amplitudes aparecen en los títulos. Si una amplitud es menor o igual
a $10^{-10}$, la vista usa el nivel de cero. Para comparar métodos usa
las cifras del inspector, porque la escala visual cambia entre cálculos.

## Controles reproducibles

1. Selecciona **Rampa**, gaussiana de radio 3, σ = 1, **De gaussiana** y
   reflexión. Pulsa **Calcular**. En (32, 32), $20+2x+y=116$ se conserva
   y el gradiente (2, 1) tiene magnitud $\sqrt{5}$ y dirección 26.56505°.
   El laplaciano se anula dentro de la tolerancia de $10^{-9}$.
2. En **Escalón**, selecciona **Centrales en entrada**. La transición de
   40 a 200 da Dx = 80 en las columnas 31 y 32 y laplacianos +160 y −160.
   Con **De gaussiana** en (32, 32) se observa Dx ≈ 58.3741 y laplaciano
   ≈ −32.8011. En la zona plana el ángulo queda indefinido.
3. En **Experimentos**, pulsa **Derivadas** para analizar la entrada activa.
   **Usar suavizado como entrada** promueve únicamente el suavizado gris
   de ocho bits de la imagen completa. Salir sin promover conserva el
   resultado previo. Los patrones de control y los recortes centrales de
   imágenes mayores de 512 píxeles en algún eje solo admiten inspección.
   En un recorte, las coordenadas y el borde se refieren al área visible.

Desde la raíz con el entorno activado se pueden repetir las comprobaciones.

```sh
python -B -m unittest discover -s tests -p 'test_spatial_*.py' -v
python -B -m validation.reference
python -B -m validation.reference --lena
```

Los dos primeros comandos usan datos sintéticos. El último requiere la
imagen de referencia local de 512 × 512. Las capturas y los resultados
de esa imagen se mantienen fuera del repositorio.
