# Etapa 7 · Convolución y correlación

¿Por qué cambia la dirección del relieve si usamos los mismos nueve pesos?
Esta práctica abre la unidad 3 de Visión I. Sigue los apartados 4.1.3,
4.2, 4.4, 4.5 y 4.6 de los [apuntes de Félix Calderón](temario.md).

La [etapa 7C](laboratorio-7c.md) añade sumas 1D sobre el perfil, explica
cómo alinear los índices con el núcleo centrado y desglosa la suma por
filas en **Ver cálculo**.

## Comparar con Lena

1. Abre la [referencia local](../README.md#ejecutar-el-laboratorio) y entra en
   **Experimentos → Convolución y correlación**. Elige **Convolución**,
   **Relieve** y borde **Réplica**. Pulsa **Aplicar**.
2. Selecciona un detalle del sombrero. **Ver cálculo** muestra las muestras,
   los pesos efectivos y los nueve productos por canal. Identifica la suma
   antes de sumar 128. Activa **Histogramas** para ver la salida cuantizada.
3. Sin promover el resultado, cambia a **Correlación** y pulsa **Aplicar**.
   Observa el mismo punto. El núcleo de relieve cambia de signo al girarlo
   180°. Por eso se invierten las luces y las sombras. En regiones constantes
   la suma es cero y el resultado vale 128 con ambos métodos.
4. Abre **Editar 3 × 3…**. Cambia un peso en la matriz izquierda y observa
   su posición en la derecha. **Cancelar** conserva la última configuración.
   **Aceptar** genera una vista previa. Puedes recuperar el último núcleo
   **Personalizado** mientras dure el experimento.
5. Prueba **Media** y **Binomial** con la misma entrada y extensión de borde.
   Sus matrices son simétricas bajo el giro. Compara los resultados con
   **Vecindades** usando 3 × 3. Para estudiar dos pasadas consecutivas,
   pulsa **Usar resultado como entrada** después de la primera.

## Definición discreta

La imagen I se indexa por fila y columna. Para un núcleo real K de lado
impar y radio r, los desplazamientos i, j recorren de −r a r y el centro
es K[0, 0] en esta notación. E extiende la imagen según el
[borde elegido](vecindades.md#bordes).

```text
Correlación   S[y,x] = Σᵢ Σⱼ K[i,j] E[y+i,x+j]
Convolución   S[y,x] = Σᵢ Σⱼ K[i,j] E[y−i,x−j]
```

En la implementación ambos recorridos leen E[y+i,x+j]. Para convolución,
el peso efectivo es K[−i,−j]. En una matriz de 3 × 3 almacenada desde
cero, el coeficiente de la posición [a,b] se toma de [2−a,2−b].
Se conserva el tamaño de la imagen y cada canal se procesa por separado.
La correlación es una suma de productos sin normalización estadística.

El editor acepta pesos enteros entre −999 y 999, divisor D entre 1 y
99 999 y desplazamiento B entre −255 y 255. La suma S se acumula con
enteros de Python. Se redondea una vez y se satura al final.

```text
q = ⌊S / D + B + 1/2⌋
salida = mín(255, máx(0, q))
```

Por ejemplo, con S = −3, D = 2 y B = 128 se obtiene 126,5 y se guarda
127. Con S = −300, D = 1 y B = 128 se obtiene −172 y se guarda 0.
El inspector conserva el cálculo con signo para el punto elegido.
Los histogramas y el encadenamiento utilizan la salida de 8 bits.
El divisor es explícito, incluso cuando la suma de pesos vale cero.

## Prueba con un impulso

Genera **Impulso** de 5 × 5. El centro vale 180. Elige **Asimétrico**
y **Ceros**. La siguiente tabla muestra los tres bloques centrales.
En el núcleo D = 45 y B = 0. Cada contribución no nula se multiplica
por 180 / 45 = 4.

```text
Núcleo escrito       Convolución         Correlación
  1   2   3            4   8  12          36  32  28
  4   5   6           16  20  24          24  20  16
  7   8   9           28  32  36          12   8   4
```

Para la salida [1,1], el impulso está abajo a la derecha de la ventana.
En convolución recibe el peso 1 y en correlación el peso 9. Así se explica
que la respuesta al impulso en convolución reproduzca la orientación del
núcleo escrito, aunque los pesos efectivos de la ventana estén girados.

## Controles reproducibles

El [motor](../image_processing/operations/convolution.py) acepta matrices
cuadradas impares de 1 a 15. El editor y el desglose trabajan con 3 × 3.
La vista previa espacia los centros, conservando todos los vecinos de la
entrada original. Las [pruebas del motor](../tests/test_convolution.py)
comparan el cálculo directo con dos pasadas separables. Las [pruebas del
panel](../tests/test_kernel_window.py) reproducen el impulso, la edición,
la cancelación y el encadenamiento. El [recorrido automático](validacion.md)
también compara la media y el binomial en toda la referencia RGB.
