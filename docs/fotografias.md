# Repaso de Visión II con fotografías

Las prácticas se comprueban con escenas sintéticas. Este repaso las abre con fotografías para encontrar
lo que esas escenas no muestran.

## Encuadre

Cada práctica analiza como máximo 512 × 512 o 256 × 256 píxeles. En una foto de 3888 × 2592 el recorte
central de 256 × 256 contiene menos del 1 % de la escena. Cuando la imagen no cabe aparece una lista junto a
**Escena**.

| Encuadre | Qué se analiza | Cuándo conviene |
| --- | --- | --- |
| Recorte | El centro, con los píxeles originales | Estudiar el ruido o la textura fina |
| Reducida | Toda la foto, con el promedio de cada celda | Reconocer objetos, regiones o contornos |

Si el lado mayor supera 1024 píxeles la práctica empieza en **Reducida**. Cada píxel de salida promedia
hasta 4 × 4 muestras repartidas en su celda. Reducir también quita ruido, así que los umbrales de una vista
no sirven para la otra. Regularización y Datos incompletos necesitan lados potencia de dos y recortan lo que
sobra después de reducir.

En Flujo y Registro la lista también se aplica a los dos archivos propios. En Panorámica las fotos se
reducen con **Lado**.

## Orientación

Una cámara puede guardar la foto acostada junto con una nota de cómo girarla. Al abrir un archivo se aplica
ese giro, que solo cambia de lugar los píxeles. Las coordenadas del inspector corresponden a la foto derecha.

## Tres experimentos

1. **Dos encuadres.** Abre una foto grande y entra en **Segmentación por clases → Unión de regiones 18C…**.
   Compara las regiones de **Recorte** y **Reducida**.
2. **Contornos.** En **Puntos y líneas → Bordes 14B…** cambia el encuadre sin tocar los umbrales. Al reducir
   desaparece la textura fina y quedan los contornos grandes.
3. **Movimiento grande.** En **Registro proyectivo** abre dos fotos tomadas desde lugares distintos.
   Compara los dos valores de **Inicio**. Sin mover, el RMSE apenas baja, porque el descenso necesita
   empezar cerca de la solución. Con [parejas de puntos](registro-proyectivo.md#inicio-con-parejas-de-puntos)
   el ajuste llega a la zona común.

## Lo que se encontró

Se recorrieron 14 prácticas con nueve imágenes, desde un retrato hasta fotos de 10 megapíxeles. Todas
terminaron. El repaso corrigió tres problemas.

- En una foto grande solo se veía un recorte pequeño del centro.
- Las fotos verticales podían abrirse acostadas.
- Regularización no abría imágenes muy alargadas, como una de 600 × 80.

## Límites

- Las fotografías usadas no se incluyen en el repositorio.
- En una foto no hay respuesta conocida. El repaso comprueba que cada práctica termina y se revisa a la
  vista, sin medir el acierto.
- El encuadre solo existe en las prácticas de Visión II. Segmentación por umbral, Fourier y las demás
  prácticas de Visión I usan el recorte central.

```sh
python -B -m unittest discover -s tests -p 'test_framing_window.py' -v
```
