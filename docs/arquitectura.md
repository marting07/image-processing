# Arquitectura del laboratorio

## Contrato de la etapa 0

La única función pública de esta etapa es `image_processing.core.image.validate_image(image) -> None`. Comprueba que la entrada sea un arreglo NumPy de tipo `uint8` con alto y ancho positivos y una de estas dos formas.

| Forma | Interpretación |
| --- | --- |
| `(alto, ancho)` | Un valor de gris por píxel |
| `(alto, ancho, 3)` | Canales rojo, verde y azul en ese orden |

Una entrada válida devuelve `None`. Una matriz gris de 1 × 1 es válida. Se rechazan, por ejemplo, una matriz vacía, una imagen de cuatro canales y una matriz de números flotantes. La validación comprueba la estructura. El orden real de los canales depende de quien proporciona la matriz.

## Etapa 1 · Del archivo al píxel

La [ventana](../image_processing/app/window.py) muestra una sesión en memoria.
[Session](../image_processing/lab/session.py) conserva el original de solo
lectura, la vista y las coordenadas. Los cambios de canal vuelven a tomar los
valores del original. La entrada encadenada corresponde a la siguiente etapa.

En **Comparar RGB**, el proceso de cálculo extrae tres planos independientes
y los vuelve a reunir con `compose_rgb`. La sesión conserva esa reconstrucción.
El [adaptador de imagen](../image_processing/adapters/images.py) interpreta la
muestra de un canal como intensidad o como índice de una paleta de 256 colores.
El selector actúa solo sobre la representación. Los cuatro visores comparten
coordenadas y propagan los cambios de zoom y desplazamiento una sola vez.

El [ejecutor](../image_processing/app/worker.py) usa un único proceso iniciado
con `spawn`. Asocia una devolución de llamada a la tarea en curso. Una solicitud
posterior retira esa devolución y reemplaza cualquier solicitud pendiente.
Un temporizador entrega los resultados al hilo de Qt. El promedio de gris
consulta una señal de cancelación al empezar cada fila. La lectura y los
patrones pueden terminar en segundo plano, pero se descartan si caducaron.

El [lector](../image_processing/adapters/images.py) valida la cabecera y
las dimensiones antes de decodificar. Solo la transferencia al visor y la
entrada de archivos usan QImage. El cálculo de color es independiente de Qt.
El límite de 16 millones de píxeles equivale a 48 MB de muestras RGB por
matriz. Entre procesos y vistas pueden coexistir varias copias. Hay que
medir el consumo antes de elevar ese límite.

## Diseño previsto para v0.1.0

Las siguientes responsabilidades describen el destino de la aplicación de escritorio en Python 3.13 y PyQt6. El cálculo deberá poder probarse sin abrir ventanas.

| Componente previsto | Responsabilidad y límite |
| --- | --- |
| `image_processing/core/` | Validación, saturación, coordenadas y bordes. Independiente de Qt, archivos y sesiones. |
| `image_processing/operations/` | Funciones puras de color, estadísticas, intensidad, ventanas, interpolación y geometría. Dependen del núcleo y de aritmética básica. |
| `image_processing/lab/` | Mantiene la sesión y decide qué solicitudes y respuestas siguen vigentes. Admite un ejecutor simulado. |
| `image_processing/adapters/` | Decodifica imágenes, genera patrones y ejecuta tareas. El lector de Qt permanece fuera del proceso de cálculo. |
| `image_processing/app/` | Presenta controles, vistas, histograma e inspector. Envía acciones a la sesión y representa el estado confirmado. |

El arranque conectará lector, sesión y ejecutor. Las pruebas usarán patrones deterministas de impulso, rampa o tablero. Para PNG y JPEG se prevé limitar el lector a la decodificación y verificar formato, dimensiones y memoria antes de reemplazar la sesión.

### Contratos numéricos previstos

- **Operaciones.** Cada transformación recibirá parámetros validados y producirá una imagen independiente de la entrada. Consultar un histograma entregará 256 conteos enteros por canal. La suma de los conteos de cada canal deberá igualar el número de píxeles.
- **Cálculo manual.** NumPy servirá para reservar y copiar arreglos, consultar sus formas y tipos y acceder por índice. Las sumas, productos, histogramas, transformadas y operaciones matriciales se desarrollarán con recorridos propios y funciones escalares. Se excluyen las reducciones vectorizadas, `numpy.linalg`, `numpy.fft`, OpenCV y los filtros de Qt.
- **Precisión.** Convertir cada muestra a entero o real de Python antes de operar. Acumular con precisión ampliada y cuantizar una sola vez al generar la imagen. Redondear los medios hacia arriba y saturar al intervalo de 0 a 255. Fourier requerirá un contrato posterior para datos reales y complejos.
- **Coordenadas.** Leer la matriz como `imagen[y, x]`, con origen en el centro del píxel superior izquierdo, columna hacia la derecha y fila hacia abajo. El zoom solo modifica la vista.
- **Geometría.** Compartir el recorrido inverso entre las transformaciones afines y proyectivas. Para cada píxel de destino, localizar su origen y aplicar vecino más cercano o interpolación bilineal. Mantener inicialmente las dimensiones de entrada. Rechazar matrices singulares y asignar fondo si la división homogénea es inválida. Explicitar el borde, el centro de giro, el sentido angular y el desempate del vecino.

### Sesión y ejecución

La sesión distinguirá original, entrada activa, vista previa y resultado completo. Al cambiar de método o parámetros, solo se podrá promover un resultado nuevo y completo. La siguiente práctica ilustra el comportamiento esperado con una imagen uniforme.

| Acción | Entrada activa | Resultado |
| --- | ---: | --- |
| Abrir la imagen | 100 | Ninguno |
| Aplicar brillo +20 | 100 | 120 |
| Cambiar a +30 | 100 | Vista previa de 130 |
| Aplicar +30 | 100 | 130 |
| Usar el resultado como entrada | 130 | Ninguno |
| Aplicar negativo | 130 | 125 |
| Restablecer | 100 | Ninguno |

El hilo de Qt controlará el estado. Para trabajo costoso se prevé un proceso persistente iniciado con `spawn`, una tarea activa y una solicitud pendiente reemplazable. Cada mensaje llevará identificadores de revisión y solicitud, sin objetos Qt. Abrir otra imagen invalidará respuestas anteriores aunque el cálculo aún esté en curso.

La cancelación se comprobará por bloques. Ante un error se conservará el último resultado válido con sus parámetros y se impedirá promoverlo si está desactualizado. El cierre deberá terminar el proceso de cálculo.

### Comprobaciones propuestas

- En una imagen constante de 90, la media de 3 × 3 en una esquina da 40 con extensión de ceros y 90 con réplica del borde.
- En `[[0,10],[20,30]]`, la interpolación bilineal en `(0.25, 0.5)` da 12.5 antes de cuantizar y 13 después. Comparar cálculos flotantes pequeños con tolerancia absoluta de 10⁻⁹ y enteros por igualdad exacta.
- La transformación identidad debe preservar incluso la última fila y columna. Incluir imágenes rectangulares, de una fila y de 1 × 1.
- Probar cancelación, error, respuesta tardía y cierre mediante tareas controladas. Verificar un arranque real con `spawn` y la atención de eventos durante el cálculo. Medir tiempo y memoria antes de fijar límites de tamaño.
