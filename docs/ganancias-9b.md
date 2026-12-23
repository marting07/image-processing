# Etapa 9B · Ganancias de los filtros de la etapa 9

Desde la raíz del repositorio, con el entorno de Python 3.13 activo, ejecuta
las [tres pruebas](../tests/test_filter_gains.py).

```sh
python -B -m unittest discover -s tests -p test_filter_gains.py -v
```

<a id="s71"></a>
## 7.1 · ¿Qué atenúa el pasa bajas?

En las páginas 149–150 se presentan la media de dos muestras y la suma
sin normalizar. Si el primer peso corresponde al índice cero, la media
tiene respuesta (1 + exp(−iω))/2, de magnitud |cos(ω/2)| para ω = 2πk/N.
La suma duplica la magnitud. El cero está en k = N/2 para N par. En k = N
se repite la continua.

En `test_periodic_two_tap_examples`, [convolve](../image_processing/operations/sequence_filter.py)
aplica la media con borde periódico a diez unos con los índices 3 a 6
elevados a dos. Los valores 1,5 caen en 3 y 7. La salida en 6 sigue siendo
2, pues sus muestras son 2 y 2. Esto explica la diferencia con la tabla
impresa, que adelanta la bajada. Dos pasadas equivalen a [1, 2, 1]/4,
con un retardo de una muestra respecto al binomial centrado del visor.

### Medida en dos ejes

En `test_constant_and_complementary_tones`, usa una constante de 128
y luego una imagen de cuatro filas y ocho columnas con dos cosenos.

```text
f[y,x] = 128 + 40 cos(2πx/4) + 20 cos(πy)
Gx = (g[0,0] − g[0,2])/80
Gy = (g[0,0] − g[1,0])/40
```

En el primer contraste se cancelan la continua y el tono vertical. En el
segundo se cancelan la continua y el horizontal. Los divisores son los
contrastes de entrada. Este método mide la ganancia con signo porque las
máscaras son reales y pares y los tonos completan periodos enteros.
Para filtros con fase arbitraria habría que medir también la cuadratura.

[filter_plane](../image_processing/lab/filtering.py) usa la FFT y su inversa
en doble precisión. Mide sobre `inverse`, antes de convertir a 8 bits.
Con ventanas de 3 × 3, corte radial de 0,25 ciclos/píxel y orden 2 según
la familia, se obtuvo la tabla siguiente. Las bajas conservaron los 128
en todo el plano constante. Para media y binomial, la diferencia máxima
con la [convolución periódica](../image_processing/operations/spatial_filter.py)
en ambas bandas fue inferior a 3 × 10⁻¹⁴. La tolerancia absoluta es 10⁻¹⁰
en las pruebas de imagen.

| Familia | Bajas Gx (0,25) | Bajas Gy (0,5) | Altas Gx | Altas Gy |
| --- | ---: | ---: | ---: | ---: |
| Media | 1/3 | −1/3 | 2/3 | 4/3 |
| Binomial | 1/2 | 0 | 1/2 | 1 |
| Ideal | 1 | 0 | 0 | 1 |
| Gaussiano | 0,606531 | 0,135335 | 0,393469 | 0,864665 |
| Butterworth | 1/2 | 1/17 | 1/2 | 16/17 |

<a id="s72"></a>
## 7.2 · Continua, signo y reconstrucción

La diferencia [−1/2, 1/2] de la página 151 da (f[n−1] − f[n])/2.
En el mismo escalón periódico, `test_periodic_two_tap_examples` obtiene
−0,5 en 3, +0,5 en 7 y cero en las demás posiciones, incluida la inicial.
La expresión 1 − exp(−iω) de los apuntes corresponde a multiplicar esa
respuesta por −2. La magnitud normalizada es |sen(ω/2)|.

En el [motor de frecuencia](../image_processing/operations/frequency_filter.py)
se construyen las altas como 1 − H. Para la media de dos muestras esto
daría [1/2, −1/2]. Para la media centrada de tres, en Nyquist,
H = (1 + 2 cos π)/3 = −1/3. Por eso las altas amplifican ese tono a 4/3.

En `test_constant_and_complementary_tones`, las cinco altas anularon la
constante. Al sumar las inversas complejas de bajas y altas de la mezcla,
el máximo de |b + a − f| fue 1,42 × 10⁻¹⁴, redondeado a tres cifras.
La [vista de altas](filtrado.md) suma 128 y satura, así que la suma de
las vistas perdería esta propiedad.

<a id="s73"></a>
## 7.3 · Qué vale la mitad en Butterworth

Las páginas 152–153 expresan **potencia** como |H|² = 1/(1 + r²ⁿ),
con r = 2πk/N para frecuencias positivas. El corte teórico k = N/(2π)
puede quedar entre índices. Allí la amplitud es 1/√2. El laboratorio
usa la misma fracción como **ganancia de amplitud** y toma r = D/c,
donde D es la distancia radial en ciclos/píxel y c el corte ajustable.
Por tanto, en D = c se miden amplitud 0,5 y potencia relativa 0,25.

En `test_butterworth_order_and_cutoff`, repite la mezcla con c = 0,25
y c = 0,5. El primer ajuste mide r = 1 y 2. El segundo mide 1/2 y 1.
Estos son los resultados redondeados de la inversa.

| Orden n | r = 1/2 | r = 1 | r = 2 |
| ---: | ---: | ---: | ---: |
| 1 | 0,8 | 0,5 | 0,2 |
| 2 | 0,941176 | 0,5 | 0,058824 |
| 4 | 0,996109 | 0,5 | 0,003891 |
| 8 | 0,999985 | 0,5 | 0,000015 |

Al duplicar la frecuencia de D = c a D = 2c, el denominador
pasa de 2 a 1 + 4ⁿ. Al aumentar el orden se estrecha la transición y la
ganancia en el corte permanece fija.
