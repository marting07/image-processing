# Geometría 5B · De una matriz a una predicción

¿Qué ocurre con los píxeles que quedan entre dos posiciones enteras? Abre
**Ondas RGB** o la [muestra local de Lena](../README.md). En **Experimentos →
Geometría**, elige **Rotación**, 18° y **Bilineal**. Abre **Explorar 5B…**.
El diálogo usa la entrada completa del experimento. Al cambiar parámetros
pulsa **Calcular**. **Volver** conserva el experimento anterior. **Usar como
entrada** encadena la salida elegida sin textos, colores de diagnóstico ni
marcadores. El ejemplo pequeño se mantiene separado de la cadena.

Para repetir los controles numéricos con datos públicos, activa el
[entorno de validación](validacion.md) y ejecuta desde la raíz

```sh
QT_QPA_PLATFORM=offscreen python -B -m unittest tests.test_forward tests.test_log_polar tests.test_homography tests.test_mapping_window -v
python -B -m validation.reference
```

El segundo comando recorre la interfaz con Ondas. Si tienes la referencia
local, añade `--lena`. No hace falta descargar fotografías para las pruebas.

## Coordenadas y composición

En el apartado 1.3 usamos centros enteros, origen arriba a la izquierda,
x hacia la derecha e y hacia abajo. La posición (x, y) indexa la matriz
como `imagen[y, x]`. Multiplica H por la columna (x, y, 1) y divide las dos
primeras componentes entre la tercera. Un denominador nulo señala el horizonte.

**1.3.1.** En un lienzo de ancho 5 y alto 3, el centro es C = (2, 1).
Gira 90° en sentido horario alrededor de C y traslada (1, −1).
La matriz es T(1, −1) T(C) R T(−C). Al aplicar de derecha a izquierda,
(2, 1) va a (3, 0) y (3, 1) a (3, 1). Si trasladas antes de girar,
el centro acaba en (3, 2). Compruébalo en
`ForwardTests.test_rotation_followed_by_translation`. Para practicar
con matrices arbitrarias consulta la [etapa 5](geometria.md).

## Interpolación

**1.3.2.** En la matriz de filas (0, 10) y (20, 30), muestrea en
(0.25, 0.5). El vecino más cercano desempata hacia arriba y da 20.
Con fracciones a y b, los pesos bilineales en orden de lectura son
(1−a)(1−b), a(1−b), (1−a)b y ab. La suma es 12.5 y el byte vale 13.
En la última fila, (0.25, 1), solo intervienen 20 y 30. Vecino da 20
y bilineal da 22.5, que se guarda como 23. Repite
`ForwardTests.test_fractional_samples_and_last_row`. En el diálogo,
selecciona un destino para ver el origen, la suma por canal y los bytes.

## Directo e inverso

**1.3.3.** El recorrido directo proyecta cada origen por H. Descarta el
horizonte y las posiciones fuera del rectángulo cerrado de centros antes
de asignar el destino por piso o vecino más cercano. Si varios orígenes
llegan al mismo sitio, queda el último en orden de filas. El inverso recorre
los destinos y muestrea con H⁻¹. Ambos conservan el tamaño y usan fondo negro.

1. En **Directo e inverso**, activa y desactiva las marcas con el giro de 18°.
   Coral identifica destinos sin llegada con origen inverso válido. Azul
   identifica los demás huecos. Amarillo cuenta cada destino con al menos
   dos llegadas una vez. El contador de orígenes fuera mide otra magnitud.
   Un píxel negro con una llegada válida conserva su color sin marca.
2. Elige **Ejemplo 4 × 6 · Escala 1,5**, **Piso** y **Bilineal**. Las cuatro
   filas contienen 1…24 en orden de lectura. H escala desde (0, 0), sin el
   centrado habitual. Pulsa **Calcular**. La primera fila directa es
   `1 2 0 3 4 0`. Cambia la asignación directa a **Vecino más cercano**.
   La fila pasa a `1 0 2 3 0 4`. Ambos dan 12 huecos interiores, 12 orígenes
   fuera y cero colisiones. Examina el destino (2, 0).
3. El inverso consulta (2x/3, 2y/3). Los 24 destinos tienen soporte.
   Antes de redondear, la rampa bilineal vale 1 + 4y + 2x/3. En (2, 0)
   da 7/3 y se guarda 2. La primera fila es `1 2 2 3 4 4`.
   `ForwardTests.test_calderon_scale_about_origin` comprueba las 24 sumas
   con tolerancia 10⁻⁹ y los bytes exactos.

El cuadro 1.1 usa piso. Al leer el cuadro 1.2 por filas, en la fila 0,
columna 2 aparece el origen [1, 0]. Por piso corresponde [0, 1].
Mantenemos la convención de ejes coherente con la rampa de la página 21.
El vecino más cercano y el piso son asignaciones distintas.

## Log-polar

**1.3.4.** Selecciona **Log-polar**. Explora una fila hacia la derecha
para aumentar el radio y una columna hacia abajo para girar en sentido
horario. Con ancho W y alto H, el centro es C = ((W−1)/2, (H−1)/2)
y R es su distancia a una esquina. Para la columna u y la fila v usamos

- θ = 2πv/H desde +x. El origen cartesiano de la muestra es C + r(cos θ, sin θ).
- La columna cero representa r = 0. Para W > 2 y 1 ≤ u ≤ W−1,
  r = 0.5 exp((u−1) ln(2R)/(W−2)). El primer tramo es lineal.
  Con dos columnas solo hay centro y R. Con una, solo centro.
- La vuelta obtiene r mediante distancia euclidiana y v mediante
  H atan2(y−Cy, x−Cx)/(2π) módulo H. Para r ≥ 0.5 y W > 2,
  u = 1 + (W−2) ln(2r)/ln(2R). En el centro asignamos (0, 0).

Esta discretización adapta el ejemplo Java al centro explícito y a H filas
periódicas. Evita ln(0) y conecta la última fila con la primera. Para las
21 parejas (4, y) del cuadro 1.3, con y de 0 a 20, comprueba ln(√(16+y²))
y atan(y/4). En (4, 2), atan2(2, 4) ≈ 0.4636 rad frente a 0.4626 impreso.

En `LogPolarTests.test_quarter_turn_shifts_rows`, un bloque de 2 × 2 con
valor 180 en una imagen de 8 × 8 gira 90°. Cada fila polar se desplaza dos
posiciones módulo ocho con ambos interpoladores. En la unión de filas con
valores 180 y 60, a mitad de camino, bilineal devuelve 120 y vecino 60.

Activa **Mostrar reconstrucción** y observa los detalles periféricos.
El error medio absoluto suma las diferencias absolutas por canal entre
entrada y vuelta y divide entre el total de muestras, incluido el fondo.
La discretización del radio y del ángulo, el recorte y la cuantización
impiden garantizar una recuperación exacta.

## Homografía por puntos

**1.3.5.** Selecciona **Homografía por puntos**. **Ejemplo** genera cuatro
pares de ajuste en las esquinas del rectángulo [0.1, 0.9]² y dos de reserva
en (0.5, 0.5) y (0.3, 0.65). Son fracciones de W−1 y H−1. En esas coordenadas
normalizadas la matriz que genera el destino tiene filas (0.92, 0.08, 0.03),
(0.08, 0.87, 0.08) y (0.18, −0.07, 1).

1. Pulsa **Calcular** y selecciona el quinto par. Los puntos amarillos
   se excluyen del ajuste. El RMSE es √(Σ‖predicción−destino‖² / n) en
   píxeles, calculado por separado en ambos grupos. Para estos pares
   generados, ambos errores deben quedar por debajo de 10⁻⁷ px.
2. Suma 4 a x′ del quinto par y vuelve a calcular. H queda igual y el
   RMSE de reserva pasa a √8 px. Desmarca **Ver proyección** para revisar
   el destino. **Usar H en Geometría** transfiere la matriz y el interpolador
   al editor sin encadenar la imagen. **Aplicar** debe reproducir la proyección.
3. Para medir correspondencias reales usa **Abrir destino…** con el mismo
   ancho y alto. Sustituye los cuatro pares iniciales de identidad con
   clics en ambas imágenes o edita la tabla. Distribuye los controles por
   el plano. La tabla acepta hasta 16 pares. Reserva puntos adicionales y
   comprueba sus errores. Sin reserva, el diálogo solo informa del ajuste.

### DLT normalizada y descomposición en valores singulares

Traslada cada conjunto a su centroide y escala su distancia media a √2.
Para cada par normalizado (x, y) → (u, v), el producto vectorial entre
(u, v, 1) y Hₙ(x, y, 1) debe anularse. Dos ecuaciones independientes
aportan estas filas a A, con Hₙ leída por filas.

```text
 0  0  0  −x −y −1   vx   vy   v
 x  y  1   0  0  0  −ux  −uy  −u
```

Minimizamos ‖Ah‖ para ‖h‖ = 1. El [método de Jacobi unilateral](../image_processing/operations/nullspace.py)
inicia V = I y B = A / max|A| para A no nula. Para columnas p y q calcula
a = p·p, b = q·q, d = p·q. Con τ = (b−a)/(2d), toma
t = signo(τ)/(|τ| + √(1+τ²)), con signo positivo para +0,
c = 1/√(1+t²) y s = tc. Sustituye el par por (cp−sq, sp+cq)
en B y en V. Omite columnas de norma ≤ 10⁻¹⁵ o |d| ≤ 10⁻¹⁴√(ab).
Exige un barrido sin cambios en hasta 100 barridos.

Las normas finales de B, reescaladas, dan el espectro. La columna de V
asociada a la norma mínima da h, incluso con ocho filas y nueve columnas.
Rechazamos puntos de ajuste repetidos, menos de cuatro pares, separación
σ₈−σ₉ ≤ 10⁻¹⁰σ₁, singularidad y max|Hₙ| max|Hₙ⁻¹| ≥ 10¹⁰.
Con las normalizaciones T₁ y T₂, H = T₂⁻¹ Hₙ T₁. Dividimos por h₃₃
si su magnitud supera 10⁻¹² max|H| y por max|H| en otro caso.

`HomographyTests` ajusta cuatro esquinas exactas y luego ocho pares con
perturbaciones de ±0.04 y hasta ±0.03 px. En tres puntos independientes
se exigen errores inferiores a 10⁻¹¹ y 0.08 px respectivamente. También
se prueban degeneraciones en ambos planos. La DLT minimiza error algebraico.
La selección de correspondencias es manual y no hay rechazo automático
de valores atípicos. El ajuste exacto de un ejemplo generado solo comprueba
el cálculo geométrico.
