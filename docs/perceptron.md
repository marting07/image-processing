# Etapa 20B · Perceptrón multicapa

Abre **Lena → Visión II → Red neuronal** (Ctrl+Shift+M) y elige **Dígitos de prueba**. Los vecinos de la
[20A](digitos.md) guardan todas las muestras y las comparan una por una. ¿Puede un método aprender de ellas y
después olvidarlas?

Esta red resume las muestras en unos miles de pesos. Los datos, sus partes y el lienzo son los de la 20A.

## Seis experimentos

Empieza con 1000 muestras fijas, 32 neuronas, paso 0,03 y la prueba sin desplazar.

1. **Aprender por épocas.** La red acierta 93,8 % en prueba. La curva verde baja casi a cero y la naranja se
   queda cerca del 5 %. Esa separación es el sobreajuste.
2. **Contra los vecinos.** Con las mismas muestras los vecinos aciertan 95,9 %. La red es algo peor, pero usa
   2410 pesos y ellos guardan 64 000 números. Con 3000 muestras son 96,0 % y 98,1 %.
3. **El tamaño.** Con 8 neuronas acierta 90,2 % y con 64, 93,4 %. Más neuronas no siempre ayudan con tan pocas
   muestras.
4. **El paso.** Con 0,003 aprende más despacio y llega a 92,4 %. Con 0,3 cada corrección se pasa de largo y se queda
   en 25,9 %.
5. **Una columna.** Desplaza la prueba una columna a la derecha. La red baja a 43,6 %, peor que los vecinos.
6. **Muestras desplazadas.** Cambia **Muestras** a **Desplazadas**. Cada época mueve cada muestra −1, 0 o 1
   columnas al azar. Con la prueba desplazada una columna acierta 89,4 %. Sin desplazar da 93,4 %. Con
   dos columnas, que nunca vio, vuelve a caer a 42,0 %.

El último experimento enseña el desplazamiento con ejemplos. La [20C](convolucional.md) lo incluye en la forma
de la red.

## Método

Cada entrada xᵢ es un nivel de la cuadrícula dividido entre 16. Se añade una entrada fija de valor 1, cuyo peso
es el sesgo. La [red](../image_processing/operations/perceptron.py) calcula

```text
aⱼ = Σᵢ wⱼᵢ xᵢ          hⱼ = máx(0, aⱼ)
zₖ = Σⱼ vₖⱼ hⱼ          pₖ = exp(zₖ) / Σₘ exp(zₘ)
E = −ln p_c             c es la clase verdadera
```

La función máx(0, a) se llama ReLU. Sin ella las dos capas equivaldrían a una sola. La salida pₖ se interpreta como la
probabilidad de cada dígito.

### Gradientes

La derivada de E respecto a cada suma se obtiene de la salida hacia la entrada.

```text
δₖ = ∂E/∂zₖ = pₖ − [k = c]
εⱼ = ∂E/∂aⱼ = Σₖ δₖ vₖⱼ   si aⱼ > 0, y 0 en otro caso
∂E/∂vₖⱼ = δₖ hⱼ          ∂E/∂wⱼᵢ = εⱼ xᵢ
```

Cada muestra corrige todos los pesos con w ← w − η ∂E/∂w. El paso η es el control **Paso**. Los εⱼ se calculan
con los pesos v anteriores a la corrección.

### Comprobar los gradientes

Un error en estas fórmulas no siempre se nota, porque la red puede aprender algo aunque estén mal. La práctica
las compara con diferencias finitas en todos los pesos de la red inicial.

```text
∂E/∂w ≈ [E(w + h) − E(w − h)] / 2h          h = 10⁻⁵
```

La diferencia máxima aparece bajo los aciertos y ronda 3 · 10⁻¹¹.

### Decisiones numéricas

- **Pesos iniciales.** Son normales con varianza 2/64 en la capa oculta, porque ReLU anula la mitad de las señales, y
  1/neuronas en la salida. Si fueran todos iguales, todas las neuronas aprenderían lo mismo.
- **Exponencial.** Se resta el mayor z antes de calcularla. El resultado no cambia y no se desborda.
- **Orden.** Las muestras se barajan en cada época con una semilla fija, así que el resultado se repite.
- **Época conservada.** Son 20 épocas y se queda la de menos errores en validación, la primera si hay empate. La
  línea blanca la señala. La prueba no interviene.
- **Desbordamiento.** Si la pérdida deja de ser finita, el entrenamiento se detiene.

## Neuronas

Selecciona un dígito. Las cuatro tarjetas muestran los pesos de las neuronas que más suman a la clase asignada y
cuánto suman. El gris medio es un peso nulo, lo claro suma y lo oscuro resta. Rara vez parecen un trozo de
dígito. Cada neurona solo ayuda en combinación con las demás.

## Caso comprobable a mano

Una entrada x = 1, una neurona con w = 2 y sesgo 0, y dos clases con pesos (1, 0) y (−1, 4). La clase
verdadera es la primera.

- La neurona da h = 2 y las salidas son 1 · 2 + 0 = 2 y −1 · 2 + 4 = 2.
- Las dos probabilidades valen 0,5 y la pérdida es ln 2 = 0,693.
- δ = (−0,5, 0,5) y ε = −0,5 · 1 + 0,5 · (−1) = −1.
- Con paso 0,1 la neurona pasa a (2,1, 0,1) y las salidas a (1,1, 0,05) y (−1,1, 3,95).
- Ahora h = 2,2 y las salidas son 2,47 y 1,53. La primera clase sube a 0,719.

La [prueba](../tests/test_digit_network.py) repite estas cuentas. También comprueba que las diferencias finitas
descubren un gradiente equivocado a propósito.

## Límites

- Toda figura recibe un dígito. Una probabilidad alta no garantiza que lo sea ni que el acierto sea seguro.
- El acierto en la prueba no vale para dibujos hechos con el ratón. En diez trazos simulados la red leyó bien entre
  cinco y diez según la configuración. Son muy pocos para compararlas.
- Otra semilla cambia el acierto unas décimas. Las diferencias pequeñas entre configuraciones no son concluyentes.
- Python calcula cada producto por separado. Entrenar tarda unos 4 segundos con los valores iniciales y más de 15 con
  3000 muestras y 64 neuronas. Cambiar el desplazamiento de la prueba o dibujar no repite el entrenamiento.

```sh
python -B -m unittest discover -s tests -p 'test_digit_network*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
