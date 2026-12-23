# Etapa 8E · Wavelets de Haar

Abre **Fourier**, selecciona gris o un canal y calcula el plano. Desde
**Wavelets 8E…** puedes reproducir los cuadros 6.5 y 6.6 y la figura 6.20
de los [apuntes de Calderón](temario.md). El recorrido público usa Ondas
RGB. Para comparar texturas usa la [copia local de Lena](../README.md#ejecutar-el-laboratorio).

## Ocho muestras

Elige **Señal · Cuadros 6.5 y 6.6**. Sigue las aproximaciones en verde
hasta el tercer nivel y lee la tabla de síntesis en sentido inverso.
El [ejemplo 1D](senal-8e.md#s631) usa semisumas y semidiferencias.
La última muestra de la tabla es 16. Cambia a 10 para comprobar el
enunciado alternativo. Con 16, prueba los umbrales 0, 4 y 9 y compara
el número de coeficientes distintos de cero con la pérdida en la señal.

<a id="s635"></a>

## 6.3.5 · Separar la aproximación y el detalle en una imagen

1. En **Subbandas · Figura 6.20**, elige **Solo LL** y recorre los niveles
   1, 2 y 3. A la izquierda, cada nivel divide el cuadrante superior
   izquierdo en [cuatro bandas](planos-8e.md#s634). Se muestra LL como
   promedio y el detalle con un desplazamiento de 128. Solo la vista se
   redondea y limita a 0–255. Pulsa en un coeficiente para leer su valor
   con signo, nivel y banda.
2. En el centro, el blanco marca las posiciones conservadas. La selección
   se comparte entre la máscara y la transformada. En la reconstrucción
   se inspeccionan los píxeles del plano original en coordenadas (x, y).
   Elige un punto en la pluma de Lena y compara su intensidad en los tres niveles.
3. Conserva también Hx, Hy o HH del nivel seleccionado para aislar su
   aportación. Los detalles más finos siguen descartados. Elige **Todas
   las bandas** para comprobar la inversión completa en cada nivel.
4. En **Haar y DCT · Igual retención**, compara la misma zona en las
   tres salidas. Cambia de reconstrucción a error absoluto multiplicado
   por cuatro o a máscara. El zoom y el desplazamiento se sincronizan.
   En las máscaras, una coordenada designa distintas funciones de base.
   En el error, el blanco satura desde 63,75 niveles de diferencia.

Desde **Experimentos** solo se puede encadenar la reconstrucción Haar
vigente y de tamaño completo mediante **Usar reconstrucción Haar**.
La aplicación conserva la entrada al cancelar, cerrar o inspeccionar
la señal. Para encadenar una DCT usa [Coseno 8D](laboratorio-8d.md).

### Por qué la imagen se vuelve cuadriculada

En dos dimensiones se usa Haar ortonormal. Cada valor LL de nivel L es
la suma de un cuadrado de lado 2ᴸ dividida entre 2ᴸ. Anular los detalles
y aplicar la síntesis divide otra vez entre 2ᴸ. Así, todos los píxeles
del cuadrado se reconstruyen con su media. La máscara conserva una
posición de cada 4ᴸ. Al añadir una banda del nivel L se duplica ese número.

| Nivel L | Cuadrado | Solo LL | Posiciones en 512 × 512 | DCT por bloque de 8 × 8 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 2 × 2 | 25 % | 65 536 | 16 |
| 2 | 4 × 4 | 6,25 % | 16 384 | 4 |
| 3 | 8 × 8 | 1,5625 % | 4096 | 1 |

En el nivel 3 la continua de cada DCT de 8 × 8 da exactamente la misma
media que la aproximación de Haar. La DCT global reparte sus posiciones
en diagonales sobre toda la imagen y puede producir otro resultado.

Los tres métodos comparten el soporte de [8D](compresion-8d.md).
Si hace falta, se refleja el borde inferior y derecho hasta múltiplos
de ocho sin repetir el extremo. Una dimensión unitaria se repite.
La fracción cuenta las posiciones blancas, incluso las de valor cero.
En 1D el umbral cuenta los valores no nulos. El tamaño de un archivo
dependería además de la cuantización y codificación.

Medimos energía retenida en el soporte extendido, y error máximo,
RMSE y PSNR con pico 255 en el área original antes de redondear. El
PSNR es infinito si el error es exactamente cero. La energía relativa
no está definida si el plano es completamente negro.

## Controles reproducibles

Ejecuta esta rampa desde la raíz con el entorno activo. Tiene dos bloques,
incluida una discontinuidad al superar 255. Los tres métodos seleccionan
la misma cantidad de posiciones, sin redondear un porcentaje intermedio.

```python
import numpy as np
from image_processing.lab.wavelet_study import study
from image_processing.operations.dct_compression import prepare

x = np.array([[(16*i + 11*j) % 256 for i in range(16)] for j in range(8)],
             dtype=np.uint8)
spectra = prepare(x)
for level in (1, 2, 3):
    views = study(spectra, level, "LL").views
    print(level, [(v.result.count, v.result.rmse) for v in views])
```

| Nivel | Posiciones por método | RMSE Haar | RMSE DCT global | RMSE DCT por bloques |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 32/128 | 27,463612 | 28,576821 | 29,805061 |
| 2 | 8/128 | 47,023930 | 41,380691 | 48,823356 |
| 3 | 2/128 | 66,627697 | 67,113610 | 66,627697 |

La [prueba de máscaras](../tests/test_wavelet_compression.py) verifica
las medias por suma independiente y la energía. Con todas las bandas
se exige error máximo inferior a 10⁻⁹ y recuperación exacta de los
píxeles tras redondear. El [recorrido](../validation/reference.py)
comprueba los tres niveles, la comparación y la señal de ocho muestras.

```sh
python -B -m unittest discover -s tests -p 'test_wavelet*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```

Añade `--lena` al último comando para repetirlo con la referencia local.
Mantén capturas, planos y medidas de imágenes privadas fuera del repositorio.
