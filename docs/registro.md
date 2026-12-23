# Etapa 10 · Registro paramétrico de imágenes

En [Geometría](geometria.md) conocíamos la transformación y buscábamos
la imagen resultante. En registro observamos dos imágenes, la **referencia**
I₁ y la **móvil** I₂, y buscamos la transformación que hace coincidir sus
intensidades. Esta práctica desarrolla el modelo afín de la sección 8.1
de los [apuntes de Félix Calderón](temario.md) y su aplicación con
Gauss–Newton y Levenberg–Marquardt.

## Práctica con Lena

1. Abre [Lena local](../README.md#ejecutar-el-laboratorio) o genera
   **Ondas RGB** de 512 × 512. Entra en **Experimentos → Registro**.
   La entrada activa se convierte a gris por promedio de canales.
   Desde el visor la referencia es el original.
2. El primer ejemplo desplaza el centro 5 píxeles a la derecha y 3 hacia
   arriba, gira 1,5° en sentido horario y amplía ambos ejes al 101 %.
   Busca el borde del sombrero. Pulsa sobre él y compara los marcadores.
   La vista móvil señala la posición fraccionaria estimada. Las otras
   tres vistas comparten la posición de referencia.
3. Alterna **Diferencia inicial** para ver qué bordes se atenúan después del
   registro. **Ampliar ×8** multiplica la diferencia visible y satura a 255.
   El inspector y la raíz del error cuadrático medio (RMSE) conservan sus
   valores. En el exterior del área común el panel indica que la muestra
   se excluyó. Allí la vista de diferencias se deja negra.
4. Abre **Ver matriz e iteraciones…**. Compara las dos primeras filas de
   las matrices generada y estimada. La última fila siempre es (0, 0, 1).
   Elige **Gauss–Newton**, pulsa **Registrar** y contrasta las trayectorias.
   El paso 0 inicia cada nivel. Compara el RMSE interior dentro del mismo
   nivel porque la escala y las muestras cambian entre niveles.
5. Prueba una traslación pura de (4, −3) con giro y cizalla nulos y ambas
   escalas al 100 %. Comprueba si la diagonal se acerca a uno y la última
   columna a (4, −3, 1). Después cambia solo la escala Y o la cizalla X.
   La simulación aplica cizalla, escala y rotación sobre el centro, y al
   final traslada. Con giro o escala, la última columna incluye el efecto
   de cambiar el origen al centro y volver.
6. **Abrir móvil…** carga una segunda captura local PNG, JPEG o [PPM P3](representacion.md) del mismo
   ancho y alto. Elige dos vistas próximas de una escena plana, con
   iluminación semejante. Solo en simulación se conoce el mapa real y se
   puede medir el error de las esquinas. **Volver a simulación** permite
   repetir la práctica con parámetros conocidos.
7. **Volver** conserva la entrada y el resultado previo. Desde Experimentos,
   **Usar alineada como entrada** encadena explícitamente el plano gris
   completo de 8 bits con su fondo exterior. **Restablecer** recupera el
   original. Las imágenes requieren al menos 32 píxeles en cada eje.
   Se usa la región central de hasta 512 × 512 sin reescalar. Si hubo
   recorte solo se permite inspección.

## Dirección del mapa y función de error

El punto de referencia (x, y) corresponde a la columna x y la fila y.
Se estima P de **referencia a móvil**. Para formar la imagen alineada
se muestrea la móvil directamente en (u, v) por interpolación bilineal.

```text
u = p₀ x + p₁ y + p₂
v = p₃ x + p₄ y + p₅
r = I₂(v, u) − I₁(y, x)
E = ½ Σ r²
```

El factor ½ simplifica la derivada y conserva el mínimo. Para cada muestra
se aproxima el gradiente (gₓ, gᵧ) de I₂ por diferencias centrales a un
píxel de distancia. Con X = x − cₓ e Y = y − cᵧ respecto al centro se
obtiene la siguiente fila del jacobiano para un incremento centrado.

```text
J = (gₓ X, gₓ Y, gₓ, gᵧ X, gᵧ Y, gᵧ)
H = Σ JᵀJ                 b = Σ Jᵀr
Gauss–Newton             H δ = −b
Levenberg–Marquardt      (H + λ diag(H)) δ = −b
```

El [solucionador](../image_processing/operations/normal_equations.py)
normaliza cada variable por la raíz de la diagonal, comprueba el rango
sin amortiguación y resuelve el sistema de 6 × 6 por Cholesky y dos
sustituciones. El signo negativo corresponde a sumar δ a los parámetros.
Para volver al origen de la imagen, el incremento de p₂ es
δ₂ − cₓ δ₀ − cᵧ δ₁. El de p₅ se obtiene de la segunda fila.

## Qué se optimiza y qué se mide

El [estimador](../image_processing/operations/registration.py) parte de la
identidad y solo recibe las dos imágenes, el método y el límite de pasos.
Construye hasta cinco niveles. Antes de tomar cada segunda muestra desde
el índice cero, suaviza por eje con (1, 4, 6, 4, 1)/16 y réplica de bordes.
El lado menor se mantiene en al menos 16 píxeles. Al pasar al nivel más
fino duplica las traslaciones y conserva la parte lineal.

- **Ajuste interior.** En cada eje de longitud L se excluyen ⌊L/5⌋ muestras
  de cada extremo y se toma un paso de ⌈L/128⌉. Se conserva esa rejilla al
  comparar candidatos y se exige espacio para el gradiente. El determinante
  lineal debe superar 0,25 para evitar reflexiones y colapsos del área.
- **Descenso.** Se aceptan únicamente pasos que reducen el error. Hay hasta
  ocho intentos. Gauss–Newton reduce el paso a la mitad. Levenberg–Marquardt
  parte de λ = 0,01 en cada nivel, multiplica por diez al rechazar y divide
  por tres al aceptar. El nivel termina por residuo cero, cambio máximo de
  las esquinas inferior a 0,01 px, falta de descenso o límite de iteraciones.
- **Evaluación final.** La [comparación](../image_processing/operations/alignment.py)
  calcula √(Σ r² / N) antes y después en los mismos N píxeles válidos, sin
  redondear la interpolación. Se excluyen las proyecciones fuera de la móvil.
  En simulación también se excluye el relleno de la generación tanto en la
  posición inicial como en cualquier vecino que aporte peso al valor final.
  Un píxel negro real sigue siendo válido. El error geométrico es la mayor
  distancia euclidiana entre las proyecciones reales y estimadas de las cuatro
  esquinas de referencia.

La interpolación y la cuantización al generar la móvil pueden dejar residuos
incluso con una buena matriz. Una región plana o franjas en una sola dirección
pueden impedir estimar los seis parámetros. Desplazamientos grandes, patrones
repetidos, oclusiones, cambios de luz o perspectiva pueden llevar a un mínimo
local. Un paso pequeño por sí solo no garantiza una buena correspondencia.

## Ejemplo a mano

Desplaza la fila [255, 0, 10, 80] un píxel a la derecha. La móvil es
[0, 255, 0, 10]. Con u = x + 1 se recupera [255, 0, 10, 0]. Las posiciones
x = 1 y x = 2 permiten evaluar ambas diferencias sin relleno. El RMSE
inicial es √((255² + 10²)/2) y el final es cero. Este ejemplo comprueba
el muestreo con P conocida. Para estimar P hacen falta variaciones en dos ejes.

La [prueba de alineación](../tests/test_alignment.py) reproduce la fila.
Otras pruebas verifican el [sistema normal](../tests/test_normal_equations.py),
la [estimación de seis parámetros](../tests/test_registration.py) y el
[recorrido interactivo](../tests/test_registration_window.py).
La [práctica 10B](laboratorio-10b.md) contrasta el jacobiano con diferencias
finitas y muestra cuándo el ajuste termina lejos de la solución.
