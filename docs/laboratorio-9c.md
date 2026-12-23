# 9C · Restauración de imágenes con Wiener

Cuando un desenfoque atenúa el detalle, dividir por su respuesta puede
multiplicar el ruido. La práctica del apartado 7.6 de Calderón compara la
inversión directa con dos formas de regularización. La [derivación de las
ecuaciones 7.41 y 7.42](wiener-9c.md#s76) incluye un ejemplo de dos píxeles.

## Práctica con Lena

1. En **Experimentos** abre la copia local de Lena o **Ondas RGB**. Elige
   **Fourier → Wiener 9C…** con gris, FFT y la imagen completa. Cada ensayo
   procesa un plano. Para repetirlo con un canal, vuelve a Fourier, selecciona
   R, G o B y recalcula.
2. Conserva **Binomial**, 5 × 5, ruido σ = 2 y semilla 76. Compara el ala
   del sombrero y las plumas en los tres paneles. Un clic lee el mismo
   píxel en las tres imágenes. Amplía y desplaza las vistas juntas.
3. Alterna **Inversa protegida**, 0,001, 0,01 y 0,1. Compara el RMSE de
   entrada y salida y la ganancia máxima. Prueba **Constante** y
   **Laplaciano** con el mismo valor. ¿Qué sucede con el brillo medio?
   La constante atenúa la continua por un factor de 1/(1 + γ). El laplaciano
   conserva esa componente porque L vale cero en el origen.
4. En **Errores absolutos ×4** busca detalle residual junto a los bordes.
   En **Respuestas en frecuencia**, selecciona el centro y luego una esquina.
   Las imágenes muestran magnitudes centradas. Para |H|, el blanco vale 1.
   Para |L| vale 8 con laplaciano y 1 con constante. Cada |G| se escala por
   su máximo indicado. Compara las ganancias numéricas al cambiar de ajuste.
   El lector conserva el signo de H y G, importante para una ventana de media.
5. Cambia la semilla y vuelve a 76. La primera observación se reproduce.
   Con ventana 1 × 1, σ = 0 y regularización cero se obtiene la identidad.
   Solo **Usar restauración como entrada** encadena la salida redondeada,
   en **Restauración** y con plano completo. Cerrar conserva la entrada previa.

## Qué se mide

La [degradación](../image_processing/operations/degradation.py) aplica la
[convolución circular](filtrado.md) con media o binomial de tamaño impar
de 1 a 15. Añade ruido gaussiano en niveles de gris, con σ entre 0 y 50.
Un generador local produce dos uniformes U y V por píxel, por filas.
La muestra es σ √(−2 ln(1−U)) cos(2πV). Los bordes opuestos son vecinos,
lo que puede introducir discontinuidades en una fotografía.

Se calcula Y con la DFT o FFT manual de la observación sin recortar.
Cambiar la penalización conserva esa observación y su espectro. La
[estimación](../image_processing/operations/wiener.py) multiplica Y
por el conjugado de H dividido entre D = |H|² + β|L|², o entre
D = |H|² + γ. Si D ≤ 10⁻¹², asigna ganancia cero y cuenta la posición.
Una posición con H = 0 y D positivo tiene ganancia cero aunque el contador
no aumente. El contador mide divisiones evitadas.

La [evaluación](../image_processing/lab/restoration.py) compara cada plano
con la referencia original antes de redondear. Para e igual al módulo de
la diferencia compleja, RMSE = √(Σ e² / número de píxeles) y
PSNR = 20 log₁₀(255 / RMSE) en dB, infinito si el error es cero.
El mapa de error redondea 4e y satura en 255. Una salida recortada puede
ocultar errores grandes. El modelo supone un núcleo conocido y uniforme.
El usuario elige la regularización y la imagen limpia solo interviene al
simular la degradación y al medir. Ningún ajuste recupera información
eliminada por completo.

## Controles reproducibles

Desde la raíz, con el entorno del proyecto activo, ejecuta las pruebas y
el [recorrido de la interfaz](../validation/reference.py) con Ondas RGB.

```sh
python -B -m unittest discover -s tests -p 'test_degradation.py' -v
python -B -m unittest discover -s tests -p 'test_wiener.py' -v
python -B -m unittest discover -s tests -p 'test_restoration*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```

Los [dos controles de 4 × 8](../tests/test_restoration_reference.py) usan
ruido determinista añadido tras el desenfoque. Las coordenadas empiezan en cero.

| Entrada y degradación | RMSE observado | Inversa protegida | Constante |
| --- | ---: | ---: | ---: |
| 100 + 90 cos(πx/2), media 3 × 3, ruido 4(−1)^(x+y) | 42,61455 | 36 | 18,62472 con γ = 1/27 |
| 100 + 30(−1)^x, binomial 3 × 3, ruido 4(−1)^x | 26 | 30 | 36,05551 con γ = 1/4 |

En el primer caso la inversión multiplica por nueve el ruido de tablero.
En el segundo, la ventana anula la frecuencia horizontal de Nyquist.
La inversa protege 11 posiciones y devuelve 100. La constante devuelve 80
y aumenta el error. Regularizar más puede empeorar una estimación.

El [ensayo de Ondas RGB de 64 × 64](../tests/test_restoration.py) en gris
con los parámetros iniciales da RMSE 5,28885 y PSNR 33,66 dB antes del
filtro. Con β = 0,01 se obtienen 3,89277 y 36,33 dB. La inversión directa
protege 283 posiciones y aun así el RMSE supera 255.
