# Fourier 8B · Del perfil de una imagen a la convolución 2D

¿Qué parte de una fila se recupera con una sola frecuencia? ¿Por qué al
desplazar un impulso cambian las fases y se conserva la magnitud? Esta
práctica recorre 5.1–5.8 de los [apuntes](temario.md). Cada guía incluye
las derivaciones y un experimento repetible con datos sintéticos.

## Recorrido en el laboratorio

Abre [Ondas RGB o la copia local de Lena](../README.md#ejecutar-el-laboratorio)
de 512 × 512. Pulsa **Fourier** y, al terminar el análisis, **Explorar 8B…**.
En el plano gris, la posición inicial (256, 256) deja ocho muestras a la
izquierda y siete a la derecha. Pulsa en la imagen para mover el perfil.
Para estudiar R, G o B vuelve a Fourier, elige el canal y pulsa **Calcular**.

1. **Armónicos**. Conserva 0, 1, 5 y 16 coeficientes. Deberías observar
   cero, la media, una aproximación compleja y la recuperación del perfil.
   Se incluyen los índices k de 0 a M−1 en orden natural. La parte imaginaria
   puede aparecer si falta el término conjugado. La tabla indica X[k],
   la gráfica inferior la síntesis en n. El deslizador usa el mismo entero
   para leer ambos dominios. Prueba también cuatro muestras y el pulso de nueve.
2. **Mariposas FFT**. En la etapa 0 comprueba la inversión de bits. Elige una
   salida en las etapas siguientes para ver las dos entradas que se combinaron.
   Compara los [costes y las sumas parciales de 5.1–5.3.3](armonicos-8b.md).
3. **Pares analíticos**. Compara las exponenciales de 5 y 5,5 ciclos.
   Cambia de magnitud a fase. El visor omite la fase si el módulo no supera
   10⁻¹² del máximo. Los [doce casos de 5.4](pares-8b.md) incluyen los tres
   ejemplos de la página 92 y las convenciones empleadas al leer las figuras.
4. **Propiedades**. Cada gráfica evalúa un lado de la identidad sobre el
   perfil. Comprueba el retardo, los dos tipos de escalamiento y Parseval.
   La [tabla de 5.5](identidades-8b.md#s5514) distingue la diferencia entre
   dos casillas de la derivada respecto de la frecuencia continua.
5. **Fourier 2D** y **Convolución 2D**. Pulsa en un mapa para inspeccionar
   la celda. Los tamaños del visor se expresan en ancho × alto y los índices
   de la tabla en [fila, columna]. El origen es la esquina superior izquierda.

Las coordenadas son locales al plano analizado. En los bordes se desplaza
la ventana hacia dentro. Si el ancho es menor que 16, el perfil se repite
periódicamente. El recorte conserva hasta 16 filas y 16 columnas disponibles.
Los ejemplos sintéticos usan sus propias dimensiones. Volver conserva la
imagen, el análisis y el resultado anterior del experimento.

<a id="s56"></a>
## 5.6 · Transformada rectangular

Para H filas y W columnas, sea i² = −1. La exponencial de la suma de
ángulos se separa en un producto. Agrupar por filas da

- `R[y,u] = Σₓ f[y,x] exp(−2πi ux/W)`
- `F[v,u] = Σᵧ R[y,u] exp(−2πi vy/H)`

La inversa conjuga las raíces y divide por W y por H en sus respectivas
pasadas. **F[0,0] es la suma de la entrada**. En Región de imagen compárala
con el recorte. En la prueba `test_rectangular_definition` el plano complejo
de dos filas (i, −2, 1+i) y (2−i, 0, 4) da 5+i en el origen. Se contrasta
cada celda con la doble suma y cada muestra de la inversa con el original
a 10⁻¹². Los mapas usan magnitud logarítmica solo para visualización.

<a id="s561"></a>
## 5.6.1 · Dos filas de cuatro muestras

Selecciona **Matriz de 2 × 4**. Las dos DFT de cuatro puntos dan R.
Cada DFT vertical de dos puntos produce la suma y la diferencia de las
filas. Selecciona [1, 1] y comprueba el cambio de 3 a 2−2i y luego a −4+4i.

| Paso | Primera fila | Segunda fila |
| --- | --- | --- |
| Entrada | 1, 2, 3, 4 | 4, 3, 2, 1 |
| R | 10, −2+2i, −2, −2−2i | 10, 2−2i, 2, 2+2i |
| F | 20, 0, 0, 0 | 0, −4+4i, −4, −4−4i |

<a id="s57"></a>
## 5.7 · Dos pasadas y reconstrucción

El [motor](../image_processing/operations/fourier.py) comparte raíces
por longitud. La DFT separable cuesta O(HW(H+W)) y radix 2 cuesta
O(HW(log₂ H + log₂ W)). **Región de imagen** usa FFT cuando ambos ejes
son potencias de dos. Si alguno falla usa DFT directa. El visor compara
el resultado con las dos pasadas directas que permiten inspeccionar R.
En el segundo caso las dos rutas reutilizan el algoritmo directo.

Para comparar ambos métodos con datos complejos, ejecuta
`test_complex_reconstruction`. Toma H = 4, W = 8 y f[y,x] = x+y+i(3y−x).
Se exige diferencia absoluta inferior a 10⁻¹⁰ entre espectros y a 10⁻¹²
al invertir la FFT por cualquiera de los dos métodos.

<a id="s571"></a>
## 5.7.1 · Coseno 2D

Selecciona **Coseno**. Con N = 128, el plano es
`cos(2π(10y+20x)/N)`. Cada exponencial de Euler aporta la mitad de la
suma de N² unos en su frecuencia y se cancela en el resto. Se obtienen
[10, 20] y [−10, −20] módulo N, es decir, [118, 108] para el segundo
pico. La directa sin escala da **N²/2 = 8192** en cada pico. El valor
N/2 de los apuntes corresponde a dividir ese espectro por N. La prueba
comprueba las 16 384 posiciones con tolerancia absoluta 10⁻⁹.

<a id="s572"></a>
## 5.7.2 · Filas desplazadas

Elige **Filas desplazadas**. La semilla 5712 fija una fila de 64 muestras
normales mediante Box–Muller, con `sqrt(−2 log(1−U)) cos(2πV)` para dos
uniformes independientes. Si a es la primera fila, f[y,x] = a[(x−y) mod 64].
Sustituir x por t+y en la doble suma deja el espectro A[u] de a multiplicado
por la suma en y de exp(−2πi(v+u)y/64). El resultado es **64 A[u]** si
(v+u) mod 64 = 0 y cero fuera de la diagonal periódica. Compara [52, 12]
con [51, 12]. La prueba contrasta todas las celdas a 10⁻⁹.

<a id="s58"></a>
## 5.8 · Convolución con la misma extensión en las dos rutas

Elige **Convolución 2D** y alterna la media de 3 × 3 con el impulso en
[1, 1]. El origen del núcleo es [0, 0]. El impulso desplaza la entrada un
píxel a la derecha y abajo. El factor de fase es exp(−2πi(u/W+v/H)) sobre
la rejilla del cálculo. La media causal incluye el píxel y sus dos
predecesores en cada eje. En la esquina superior izquierda el modo lineal
solo recibe f[0,0]/9. En el circular entran también muestras del otro borde.

La suma espacial acumula `h[j,i] f[y−j,x−i]`. Agrupar en la DFT cada copia
desplazada deja el factor de fase de su retardo. La suma de esos factores
ponderados es la DFT de h. Se invierte el producto de espectros para
comparar con la suma espacial antes de redondear.

- **Circular** usa índices módulo H y W. Si el núcleo excede algún eje,
  se suman sus pesos coincidentes en la rejilla.
- **Lineal con ceros** extiende ambos operandos a (H+h−1) × (W+w−1)
  para un núcleo de h filas y w columnas. Así ningún término de la cola
  se suma al inicio. Un recorte de 16 × 16 y la media dan 18 × 18.

En `test_convolution_support`, f tiene filas (1,2,3) y (4,5,6), y el núcleo
tiene filas (1,2) y (3,4). Compara las salidas completas con estas matrices.

```text
Circular             Lineal
43 35 45              1  4  7  6
31 23 33              7 23 33 24
                     12 31 38 24
```

La diferencia máxima entre métodos debe ser menor que 10⁻¹² en este
ejemplo. El [comparador](../image_processing/operations/fourier_planes.py)
admite hasta 64 muestras por eje de entrada y nueve por eje del núcleo.

## Controles reproducibles

Con el entorno del [proyecto](../README.md) activo, ejecuta desde la raíz

```sh
python -B -m unittest discover -s tests -p 'test_harmonics.py' -v
python -B -m unittest discover -s tests -p 'test_fourier*.py' -v
python -B -m validation.reference
```

Las [pruebas de planos](../tests/test_fourier_planes.py) incluyen las
matrices anteriores. Las [pruebas del visor](../tests/test_fourier_study.py)
usan Ondas RGB. Para repetir el recorrido de referencia con tu copia privada
ejecuta `python -B -m validation.reference --lena`. No incluyas la imagen,
sus perfiles ni capturas en el repositorio.
