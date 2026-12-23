# Etapa 8D · Del coseno a la compresión

Abre **Fourier**, elige gris o un canal R, G o B y calcula el plano.
En **Coseno 8D…** puedes comparar dos reconstrucciones con el mismo
número de coeficientes. Usa **Ondas RGB** para repetir el recorrido
público o la copia [local de Lena](../README.md#ejecutar-el-laboratorio)
para inspeccionar bordes y texturas.

## Una imagen, dos escalas

1. Con el plano gris de 512 × 512, deja el 10 % solicitado. Observa la
   pluma y el ala del sombrero en Lena. Amplía con la rueda y arrastra
   para desplazar las dos vistas. Pulsa un punto en cualquiera de los
   paneles para leer el nivel de entrada, ambas estimaciones y los errores.
2. Cambia a **Máscara**. El blanco indica una posición conservada, aunque
   el coeficiente valga cero. Ahora pulsas un índice de frecuencia. A la
   izquierda se lee la fila y columna del espectro completo y a la derecha
   las del espectro local, de 0 a 7. Cada continua local comienza una
   nueva diagonal. La misma posición en pantalla representa dos bases
   distintas.
3. Alterna con **Error absoluto ×4**. Ambos mapas muestran el valor
   absoluto del error multiplicado por cuatro y saturado a 255. Las
   métricas y el inspector usan valores anteriores al redondeo y al
   recorte de intensidad. El máximo detecta pérdidas locales que el RMSE
   puede ocultar. La energía de una entrada negra aparece como un guion.
4. Prueba 25, 80 y 100 %. La comparación redondea primero en cada bloque
   y aplica el total a la ruta global. **Global · Figura 6.17** compara
   la entrada con una única reconstrucción y redondea una vez sobre la
   imagen entera. El porcentaje describe posiciones espectrales. Obtener
   un tamaño de archivo requiere cuantización y codificación.

| Solicitud | Por bloque | Por método en la comparación | Fracción efectiva | Solo global |
| ---: | ---: | ---: | ---: | ---: |
| 10 % | 6 | 24 576 | 9,375 % | 26 214 |
| 25 % | 16 | 65 536 | 25 % | 65 536 |
| 80 % | 51 | 208 896 | 79,6875 % | 209 715 |
| 100 % | 64 | 262 144 | 100 % | 262 144 |

En otras dimensiones se refleja el borde inferior y derecho hasta completar
bloques. El visor indica el soporte de las máscaras. El error se mide solo
sobre el rectángulo original. Consulta la [derivación y la rampa de dos
bloques](compresion-8d.md#s625) para repetir las cuentas.

Desde **Experimentos** puedes seleccionar **Usar global** o **Usar bloques**
en la vista de reconstrucción del plano completo. Se encadena la imagen
gris redondeada y limitada a 0–255. Cerrar el diálogo conserva la entrada.
Los recortes, los ejemplos y las vistas de análisis quedan fuera de la cadena.

## Del vector al plano

- **Extensión par** muestra el [caso de cuatro muestras](bases-8d.md#s612)
  con periodo siete. Contrasta los términos reales de la DFT con el coseno
  y comprueba que la inversa recupera ambos extremos.
- **DCT I–IV de una fila** centra un segmento de hasta 64 muestras donde
  pulses. Compara las [bases ortonormales y sus inversas](bases-8d.md#s622).
  El índice n recorre muestras y k recorre coeficientes. Coincidir en el
  índice de la tabla no implica correspondencia espacial. La I exige N ≥ 2.
- **Filtrado con ruido** conserva los primeros K términos de la DCT-II.
  Compara K = 0, 16 y 64 frente a la [sinusoidal limpia](ruido-8d.md#s623).
  Con la semilla 623, K = 16 reduce el RMSE de 0,322951 a 0,158584.
- **Dos pasadas** alterna el orden de los ejes en una
  [matriz de 3 × 5](planos-8d.md#s624). Cambia la matriz intermedia.
  La salida debe coincidir con la doble suma a menos de 10⁻⁹.

## Controles reproducibles

En el entorno del proyecto, desde la raíz, ejecuta

```sh
python -B -m unittest discover -s tests -p 'test_dct*.py' -v
python -B -m unittest discover -s tests -p 'test_cosine*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```

El [recorrido](../validation/reference.py) usa Ondas RGB. Con la copia
privada disponible, añade `--lena` al último comando. El control al 100 %
exige píxeles idénticos tras redondear y error máximo inferior a 10⁻⁹ en
doble precisión. Para medir latencia, abre el diálogo y luego cambia la
retención sin cerrar la ventana. La primera lectura incluye el análisis
del plano. Las siguientes reutilizan ambos espectros.
