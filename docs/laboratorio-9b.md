# Etapa 9B · Bandas y orientación

Abre **Fourier**, elige el plano gris de **Ondas RGB** o la
[copia local de Lena](../README.md#ejecutar-el-laboratorio) y calcula
la transformada. Pulsa **Bandas 9B…** junto al botón para volver.

## Qué cambia al girar el filtro

1. En **Paso y rechazo de banda**, conserva 0,125 ciclos/píxel, normal
   de 0° y σ = 0,025 ciclos/píxel. La frecuencia corresponde a un periodo
   de ocho píxeles. En 512 × 512, los centros quedan a 64 posiciones a
   ambos lados de la continua. Pulsa en la máscara para leer las ganancias
   de paso y rechazo y la magnitud de la entrada en esa frecuencia.
2. Cambia la normal a 45°, 90° y 135°. El ángulo crece en sentido horario
   desde x positivo porque y apunta hacia abajo. Una normal a 0° busca
   franjas verticales. A 90° busca horizontales. Observa la pluma, el
   borde del sombrero y las líneas del fondo. Compara el mismo píxel en
   la entrada, el paso y el rechazo mediante la selección y el zoom común.
3. En **Gabor · Orientación** conserva la frecuencia y varía la normal.
   La [envolvente espacial](gabor-9b.md#s751) usa σ en píxeles. Al
   aumentarla se extiende el soporte y se estrecha la selección espectral.
   Compara la parte real, la imaginaria y el módulo. Los máximos muestran
   la respuesta local. El RMS resume todo el plano y puede incluir algo
   de continua porque el núcleo no se corrige para tener media nula.
4. En **Señales · Sintonización** reproduce los [ejemplos de tres tonos,
   ruido y 100 Hz](bandas-9b.md). Para los apartados 7.1–7.3 usa el botón
   **Filtrado…** de Fourier y la [guía de ganancias](ganancias-9b.md).
   En Butterworth el valor 0,5 del laboratorio se refiere a amplitud.
   En la expresión de los apuntes se refiere a potencia.

## Del centro a la máscara

Sea f la frecuencia radial y θ el ángulo de la normal. Se calcula
(fx, fy) = f (cos θ, sen θ) y el centro de la DFT (u, v) = (W fx, H fy).
En cada eje la distancia se mide en ciclos/píxel con período uno. Para
la coordenada espectral q y el centro c = (fx, fy) se usa la respuesta

```text
G(q) = exp(−(d(qx)² + d(qy)²) / (2σ²))
H(q) = min(1, (G(q−c) + G(q+c)) / (1 + G(2c)))
```

La [máscara](../image_processing/operations/oriented_band.py) toma el
segundo lóbulo por reflexión circular del primero para mantener la
simetría conjugada incluso en Nyquist. La multiplicación y la inversa
usan el orden natural de Fourier. Solo se centra la presentación. El
paso p conserva el signo y el rechazo r = entrada − p se calcula antes
de redondear. El borde es periódico y puede mezclar extremos opuestos.

Los mapas con signo muestran 128 + 4 veces la respuesta. El módulo
de Gabor muestra 4 veces su magnitud. Las vistas se redondean y saturan
a 0–255. El inspector y el RMS utilizan la respuesta original en doble
precisión. En **Experimentos**, solo el rechazo vigente del plano completo
se puede encadenar con **Usar rechazo como entrada**. Los mapas amplificados,
los recortes y las señales quedan fuera de la cadena.

## Controles reproducibles

En un plano de 8 × 16 se suman 120, una secuencia horizontal periódica
(40, 0, −40, 0) y otra vertical (30, 0, −30, 0). Para f = 0,25 y
σ = 0,01, la normal de 0° aísla la primera y la de 90° la segunda.
El RMS esperado es 40/√2 o 30/√2. El rechazo conserva la constante y
la otra trama. La [prueba](../tests/test_orientation.py) compara cada
píxel con la solución analítica a 10⁻¹⁰ y comprueba centros fraccionarios
y matrices impares. Las [pruebas de Gabor](../tests/test_gabor.py)
contrastan la suma directa y dos pasadas separables.

Desde la raíz, en el entorno del proyecto, ejecuta

```sh
python -B -m unittest discover -s tests -p 'test_filter_gains.py' -v
python -B -m unittest discover -s tests -p 'test_band*.py' -v
python -B -m unittest discover -s tests -p 'test_gabor.py' -v
python -B -m unittest discover -s tests -p 'test_orientation*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```

El [recorrido](../validation/reference.py) verifica el giro de los dos
lóbulos, la respuesta compleja y la sintonía. Para repetirlo con la
referencia privada añade `--lena` al último comando. Conserva capturas,
medidas y datos locales fuera del repositorio.
