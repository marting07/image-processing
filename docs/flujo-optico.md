# Etapa 12 · Flujo óptico con Lucas–Kanade

Abre **Lena → Flujo** o genera **Ondas RGB** de 512 × 512 y pulsa **Flujo** (Ctrl+K).
El laboratorio construye un segundo fotograma con un giro horario de 1° y
una traslación de (3, −2) píxeles. Selecciona una flecha cerca del centro
y otra en una esquina. ¿Por qué varían las direcciones si ambos puntos
pertenecen a la misma imagen?

## Tres experimentos

1. **Traslación.** Pon Δx = 4, Δy = −3 y Giro = 0°. Conserva ventana 11 × 11,
   paso 16, tres niveles y 12 iteraciones. Pulsa **Estimar**. Las flechas
   deberían apuntar a la derecha y hacia arriba. El desplazamiento esperado
   mide √(4² + 3²) = 5 px. Con **Longitud de flechas** en 2×, el dibujo mide
   10 píxeles de imagen antes del zoom. Las medidas permanecen iguales.
2. **Escala de búsqueda.** Baja a un nivel y vuelve a estimar. Activa
   **Descartes** y compara el porcentaje de válidos junto con el error medio.
   Selecciona una flecha y abre **Ver sistema e iteraciones…**. Repite con
   tres niveles y sigue el mismo centro desde la imagen reducida al nivel 0.
3. **Giro.** Pon ambas traslaciones en cero y Giro = 1,5°. Desactiva **Imagen**
   para aislar las flechas. El movimiento es tangente al círculo en primera
   aproximación y su magnitud aumenta con la distancia al centro geométrico
   (255,5, 255,5). Alterna **Campo conocido** para contrastarlo con el estimado.

La flecha amarilla señala la selección. Un punto representa movimiento nulo
y una cruz coral indica un descarte en el campo mostrado. Haz clic en el
campo o en el primer fotograma para elegir el centro de rejilla más cercano.
En el segundo eliges el destino estimado válido más próximo. Amplía los
fotogramas para ver los contornos de las ventanas. El inspector conserva la
estimación y, en simulaciones, incluye también el valor esperado.

## De dos intensidades a un vector

Usamos coordenadas de imagen con x hacia la derecha e y hacia abajo.
Un punto p del primer fotograma pasa a p + d en el segundo, con d = (u, v)
en píxeles por par. El [registro afín](registro.md) de la etapa 10 ajusta
un mapa global. Aquí cada pequeña ventana W tiene su propia traslación.
Suponemos que el brillo de la escena se conserva y que el desplazamiento es
aproximadamente constante dentro de W. Seguimos la idea de minimizar
iterativamente diferencias de intensidad de [Lucas y Kanade (1981)](https://publications.ri.cmu.edu/an-iterative-image-registration-technique-with-an-application-to-stereo-vision-ijcai).

Para cada muestra q de la ventana se interpola I₂ bilinealmente y se
calcula el residuo. La variante implementada fija el gradiente de la primera
imagen durante el ajuste de cada nivel. Las derivadas usan diferencias
centrales, por ejemplo Ix = (I₁(x+1,y) − I₁(x−1,y)) / 2.

```text
r(q) = I₂(q + d) − I₁(q)           g(q) = (Ix, Iy)ᵀ
E(δ) = Σ_W (r + gᵀδ)²
G = Σ_W g gᵀ = [[A, B], [B, C]]    b = −Σ_W r g
G δ = b                             D = A C − B²
δu = (C bx − B by) / D              δv = (A by − B bx) / D
d ← d + (δu, δv)
```

El [motor](../image_processing/operations/optical_flow.py) recorre las
muestras, acumula las cinco sumas y resuelve el sistema 2 × 2 a mano.
En la tabla, cada fila contiene el desplazamiento inicial y la corrección
propuesta en píxeles de ese nivel. Un intento puede terminar en descarte.

### Caso comprobable a mano

En coordenadas relativas al centro (16, 16), toma I₁ = x² + y² e
I₂ = (x−1)² + (y+1)². Usa una ventana de 5 × 5, un nivel y d inicial cero.
El gradiente es (2x, 2y) y el residuo inicial es −2x + 2y + 2.
Como Σ de x² para x de −2 a 2 vale 10, A = 4 · 5 · 10 = 200.
Por simetría C = 200 y B = 0. Resultan b = (200, −200) y δ = (1, −1).
Al repetir, el residuo y la corrección valen cero. La
[prueba del parche cuadrático](../tests/test_optical_flow.py) comprueba
las sumas, el incremento, la textura y la convergencia. Con una sola
iteración falta verificar la convergencia.

## Pirámide y criterios de aceptación

La [pirámide de imágenes](../image_processing/operations/pyramid.py)
permite aproximar movimientos mayores antes de refinarlos a resolución
completa, siguiendo el enfoque de [Bouguet](https://web.stanford.edu/class/cs231m/references/pyr-lucas-kanade-feature-tracker-bouget.pdf).
Estas son las decisiones numéricas de la práctica.

- Los centros parten de (ancho // 2, alto // 2) con un paso de 8 a 64 px
  y margen de un radio más un píxel para derivar. Una ventana impar de
  5 a 21 px conserva su tamaño en cada nivel.
- Se piden de uno a cuatro niveles contando el original. Mientras ambos ejes
  midan al menos 32, se filtra cada eje con [1,4,6,4,1] / 16, se replican
  bordes y se toman índices pares. Los centros se redondean al entero más
  próximo, con empates hacia arriba. Se omiten plantillas gruesas sin soporte.
- Se inicia en cero. Cada nivel más fino duplica el último desplazamiento
  válido. Si falla un refinamiento grueso se conserva la predicción de
  entrada a ese nivel. El nivel 0 determina el estado final.
- **Textura insuficiente.** Si λ mínima de G dividida entre N muestras es
  menor que 0,02, se evita la división. En una zona uniforme no hay gradiente.
  Un borde recto aislado solo permite medir el movimiento normal al borde.
- **Ventana fuera del cuadro.** Todas las muestras de la ventana desplazada
  deben tener sus cuatro vecinos para la interpolación bilineal.
- **Ajuste inestable.** Se rechaza un incremento mayor que el radio o la
  falta de convergencia en el máximo de 1 a 30 iteraciones. Cuando la norma
  del incremento baja a 0,03 px o menos, se vuelve a medir el RMSE de
  intensidad en la posición actualizada. Se acepta hasta máx(2, √((A+C)/N)).
  Estos umbrales se diseñaron para grises de 8 bits.

## Cómo interpretar la medición

La cobertura divide los vectores válidos entre todos los centros. La
magnitud media promedia √(u²+v²) sobre los válidos. En simulación, el
[laboratorio](../image_processing/lab/flow.py) proyecta cada centro con
la matriz conocida solo después de estimar. El error de punto final
(EPE) es la media de las distancias entre los destinos estimado y conocido,
en píxeles, para centros válidos cuyo destino conocido cae en el cuadro.
Se muestra el número de puntos evaluados. Sin observaciones se omite
la media. El RMSE de intensidad y el EPE miden cantidades distintas.

Al cambiar parámetros puede variar qué puntos entran en la media. Una
textura repetida puede producir una coincidencia incorrecta con poco
residuo. Oclusiones, cambios de luz y ventanas que cruzan dos movimientos
también dificultan el ajuste. La práctica estima movimiento aparente entre
dos fotogramas sobre una rejilla dispersa. El método de Horn y la
regularización de un campo denso corresponden a [Visión II](temario.md).

### Mejora posible · Comprobación de ida y vuelta

Los criterios actuales revisan la textura, el soporte y el residuo de cada
ventana. Un vector erróneo puede cumplirlos en una pared casi lisa con ruido o
en un patrón repetido. Se observó con las [secuencias de Middlebury](https://vision.middlebury.edu/flow/data/)
en gris, por inspección visual del par de fotogramas 10 y 11. En Walking hay
flechas desordenadas sobre la pared y en Urban3 hay flechas en sentido
contrario sobre fachadas de rayas. En Urban3 persisten con cuatro niveles.

Una mejora consiste en estimar también el flujo del segundo fotograma al
primero. Si d es el vector de ida en p y d′ el de vuelta en p + d, un vector
coherente debe regresar a su origen.

```text
e(p) = ‖d(p) + d′(p + d(p))‖        se descarta p si e(p) > τ
```

- **Coste.** Cada vector aceptado requiere un segundo ajuste piramidal, con
  origen fraccionario en p + d. El tiempo de estimación se acercaría al doble.
- **Beneficio esperado.** Descartar vectores inconsistentes, también en
  oclusiones. La cobertura bajaría.
- **Límite.** Una correspondencia equivocada puede ser coherente en ambos
  sentidos, sobre todo en patrones periódicos. La comprobación no la detecta.
- **Para validarla.** Elegir τ y medir el EPE y la cobertura antes y después
  en simulaciones y en secuencias con movimiento conocido.

No está implementada. Se prioriza el tiempo de respuesta de la práctica.

## Ver una secuencia

Pulsa **Abrir fotogramas…** y selecciona todas las imágenes de la secuencia,
de 2 a 60. Se ordenan por nombre y los números se comparan por su valor, de
modo que `toma2` precede a `toma10`. Con N fotogramas se estiman N − 1 campos,
uno entre cada imagen y la siguiente. Se dibujan sobre la primera del par.

- El control inferior recorre los pares y **Reproducir** los muestra en
  bucle. Se conservan el centro elegido y el encuadre.
- Los pares terminados se pueden consultar mientras avanza el resto.
  **Cancelar** los conserva. **Estimar** vuelve a calcular la secuencia.
- Las flechas miden píxeles por par. Para pasar a píxeles por segundo,
  multiplícalas por los fotogramas por segundo de la captura.

Conviene una cámara fija y un movimiento de pocos píxeles entre tomas. Si hay
saltos grandes, prueba más niveles o fotogramas más seguidos. Cada par se
estima por separado, sin seguir el mismo punto a lo largo de la secuencia.

Sin archivos propios, sube **Fotogramas** en la simulación, por ejemplo a 6, y
pulsa **Estimar**. El movimiento M se repite entre vecinos. El fotograma k se
obtiene al aplicar Mᵏ a la imagen original, así que el suavizado de la
interpolación no se acumula. M es también el campo conocido de cada par.

Se admiten PNG, JPEG y [PPM P3](representacion.md) del mismo tamaño, con al
menos 32 px por eje. Se trabaja en gris sobre la región central de hasta
512 × 512. Si eliges un único archivo, se compara con la imagen actual. La
vista conocida y el EPE requieren la simulación. **Simular** vuelve a generarla.

Desde **Experimentos**, con la imagen completa y al menos un vector válido,
**Usar segundo en gris como entrada** encadena únicamente el segundo plano,
sin las marcas ni las flechas. Solo está disponible con un par, no con una secuencia. **Volver** conserva la entrada y el resultado
previos. Para reproducir las comprobaciones consulta la
[guía de validación](validacion.md) y las [pruebas del panel](../tests/test_flow_window.py).
