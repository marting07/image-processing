# 9E · Filtro de membrana

Abre [Lena local](../README.md#ejecutar-el-laboratorio) o **Ondas RGB**.
En **Fourier**, usa el plano gris completo y FFT. Pulsa **Membrana 9E…**.
El diálogo usa el plano y el espectro vigentes. Si cambias de canal o de
región en Fourier, recalcula el análisis antes de abrirlo.

## Imagen y energía

La [derivación de la membrana](membrana-9e.md) parte de la figura 7.28 y
llega al algoritmo 6 de Calderón. El filtro reduce las diferencias entre
vecinos a cambio de apartarse de la imagen observada g. Para leer el visor
usa las siguientes cantidades, evaluadas antes de redondear.

| Medida | Cómo interpretarla |
| --- | --- |
| Fidelidad D | Suma de los cuadrados de f − g. Vale cero cuando la salida coincide con la entrada. |
| Rugosidad S | Suma de las diferencias al cuadrado hacia la izquierda y hacia arriba, con borde periódico. |
| Energía U | D + λS. Compara U(g) con U(f) **al mismo λ**. |
| Cambio RMS | Raíz de D dividida por la raíz del número de píxeles, en niveles de gris. |
| Residuo espacial | r = f + λLf − g, con Lf igual a cuatro veces el centro menos sus cuatro vecinos. |

1. Elige **0** y confirma que la imagen se conserva al cuantizar. La
   aritmética de Fourier puede dejar diferencias de redondeo en doble precisión.
2. Prueba **0,1**, **1** y **10**. Pulsa en las plumas del sombrero y amplía
   la vista. Los tres planos espaciales comparten selección, zoom y posición.
   El cambio se visualiza como 4|f − g|, redondeado y saturado en 255.
   El residuo mide el cumplimiento de la ecuación, incluso cuando el cambio
   es grande. La imagen observada sirve para medir el cambio, sin asumir
   que sea una referencia limpia.
3. En **Ganancia H**, inspecciona el centro y una esquina. La continua
   siempre vale 1. El blanco representa ganancia 1 y el negro ganancia 0.
   En un plano de dimensiones pares la esquina superior izquierda vale
   1/(1 + 8λ). Con **1000** la respuesta se concentra cerca de la continua.
   Compara S y D por separado con el resultado de **1**.
4. Examina los márgenes. La primera y la última fila se consideran vecinas,
   igual que las columnas extremas. Una discontinuidad entre lados opuestos
   puede modificar ambos márgenes.

El laboratorio admite λ de 0 a 1000. El cálculo usa la inversa de Fourier
del método seleccionado, con FFT en modo comparación. Solo **Experimentos**
permite **Usar solución como entrada** y requiere la vista de imagen
completa y vigente. La promoción redondea la parte real al entero más
cercano con empate hacia arriba y limita el nivel al intervalo 0–255.
Un recorte sirve para inspeccionar y conserva su propio borde periódico.
Al volver a Fourier sin promover se conserva la entrada anterior.

## Señal y bordes

Con el impulso de cuatro muestras y λ = 1, pulsa en la última muestra.
La cadena de extremos libres da 1/21 y el anillo periódico da 3/15.
El anillo conecta la última muestra directamente a la primera.
Elige después **Fila de la imagen** y cambia la fila. Se resuelve el
problema unidimensional aislado. La solución 2D también incorpora las
filas adyacentes.

La gráfica inferior utiliza 128 frecuencias centradas, independientemente
de la longitud de la señal superior. Compara λ = 1 y 1000 en las figuras
7.29 y 7.30. En Nyquist, k = −64, la ganancia pasa de 1/5 a 1/4001.
El peso actual comparte la curva de referencia cuando los valores coinciden.
Al volver a la imagen se aplica el peso elegido.

## Probabilidad, ML y MAP

La [guía de probabilidad](probabilidad-9e.md) reconstruye los apartados
7.11.1–7.11.5. Parte de **Figura 7.27**, edita los cuatro conteos y prueba
**Independencia** y **B vacío**. Compara P(A | B) con P(B | A) y observa
la posterior de B y su complemento dada A. Un condicionante vacío deja
la probabilidad condicional indefinida.

Con observaciones 1, 2 y 6 y ambas varianzas en 0,5, cambia la media previa
de 0 a 3. El máximo de verosimilitud (ML) se mantiene en 3 y el máximo
posterior (MAP) pasa de 2,25 a 3. Cada curva se divide por su máximo
teórico para facilitar la lectura. Esta demostración estima una media
común. En la imagen, la información previa relaciona píxeles vecinos
mediante sus diferencias. Los controles gaussianos son independientes de λ.

## Controles reproducibles

En el [control espacial de 2 × 3](../tests/test_membrane.py), con λ = 1,
se construye g a partir de f sumando el laplaciano periódico. En dos filas
los dos vecinos verticales coinciden y ambos cuentan. El [motor](../image_processing/operations/membrane.py)
recupera f con la DFT directa.

```text
g                  f
31  37  63         40  42  45
41  55  25         41  44  40
```

La energía pasa de 6824 a 900, descompuesta en D = 776 y S = 124.
Se exige residuo máximo menor que 10⁻⁹. El [recorrido de la interfaz](../validation/reference.py)
prueba los pesos 1 y 1000 en Ondas RGB de 512 × 512 y verifica el residuo,
la ganancia, las fronteras 1D y el ejemplo de Bayes.

```sh
python -B -m unittest discover -s tests -p 'test_membrane*.py' -v
python -B -m unittest discover -s tests -p 'test_probability.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
