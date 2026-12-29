# Etapa 21C · Verificación con fotografías reales

Abre **Lena → Visión II → Rostros sintéticos** (Ctrl+Shift+F) y pulsa **Fotos 21C…**. La pregunta es la de la
[21A](rostros.md), si dos fotos son de la misma persona, pero las fotos son de personas de verdad.

Las fotos se leen de una carpeta de tu equipo. La práctica no las copia, no las envía y no guarda nada.

## Preparar las fotos

Se usa [MUCT](http://www.milbo.org/muct), un corpus de voluntarios para uso académico.

1. Descarga del [repositorio oficial](https://github.com/StephenMilborrow/muct) los archivos `muct-a-jpg-v1.tar.gz`, de
   la cámara frontal, y `muct-landmarks-v1.tar.gz`.
2. Descomprime los dos en una misma carpeta **fuera del repositorio**.
3. Pulsa **Elegir carpeta…** y elige esa carpeta.

> El corpus pide respetar la privacidad de los voluntarios y no reproducir sus fotos en documentos públicos, sobre
> todo en páginas web. No subas fotos, recortes ni capturas de esta práctica.

## Cinco experimentos

Empieza con error añadido 0, movimiento 0, 1 % admitido, corrección completa y suavizado 2. Elige 276 personas para
repetir estas cifras. Con 80 se lee mucho antes, pero solo hay 98 parejas de la misma persona.

1. **Un resultado engañoso.** Sin alinear se rechaza el 19,9 % de las parejas de la misma persona. Por los ojos se
   rechaza el 31,8 % y por los ojos y la boca, el 32,4 %. Parece que alinear estorba.
2. **De dónde sale.** Pon **Mover cada foto** en 1 px. Sin alinear se pasa al 30,1 %. Con 2 px se rechaza el 56,2 % y
   con 4 px, el 79,2 %. Las otras dos no cambian, porque los puntos se mueven con la foto.
3. **La luz.** Vuelve a 0 y cambia **Intensidad**. Con los ojos y la boca se rechaza el 77,4 % sin corregir, el 58,0 %
   con media y contraste y el 32,4 % al restar además un plano.
4. **Marcar peor.** Con 0,5 px de error añadido los ojos y la boca rechazan el 36,9 % y con 1 px, el 56,8 %. Solo con
   los ojos son el 44,9 % y el 67,6 %. El tercer punto ayuda cuando las marcas son imprecisas.
5. **El umbral.** Si se admite 5 %, los ojos y la boca rechazan el 15,5 % y se acepta el 4,2 % de las parejas
   distintas. Si se admite 0 %, se rechaza el 88,1 %.

### Por qué gana no alinear

Las fotos de cada persona se hicieron seguidas y sin levantarse de la silla. La cara queda casi en el mismo sitio y
con el mismo tamaño, así que comparar siempre la misma zona compara también dónde estaba sentada cada persona.

Se puede comprobar sin mirar ninguna imagen. Las seis coordenadas de los ojos y la boca distan 3,5 px de mediana entre
fotos de la misma persona y 22,9 px entre personas distintas. Solo con ellas, la foto más parecida es de la misma
persona en el 49 % de los casos.

Dos fotos hechas en días distintos no tendrían esa ventaja. **Mover cada foto** la quita.

## Las fotos

| Personas de MUCT | Fotos de cada una | Luces |
| --- | --- | --- |
| 0 a 90 | 3 | q, r, s |
| 200 a 307 | 3 | t, u, v |
| 400 a 451 | 2 | w, x |
| 600 a 624 | 2 | y, z |

Son 276 personas y 751 fotos frontales de 480 × 640. Las personas elegidas se reparten por todo el corpus y se alternan
entre validación y prueba. Con 276 hay 375 fotos de prueba, que forman 336 parejas de la misma persona y 69 789 de
personas distintas. Todas las fotos de una persona están en la misma parte.

## Método

1. **Puntos.** El [lector](../image_processing/adapters/muct.py) toma del archivo `muct76-opencv.csv` las dos pupilas y
   el centro de la boca, marcados a mano. Son los puntos 31, 36 y 66 contando desde 0. Se omiten las filas `ir…`, que
   describen espejos sin foto, y las otras cámaras.
2. **Reducción.** Cada píxel de la foto de 96 × 128 promedia 16 muestras de una celda de 5 × 5. Después se pasa a gris.
   Los ojos quedan a unos 18 píxeles.
3. **Comparación.** El recorte, la corrección de la luz y el umbral son los de la [21A](rostros.md#método).
4. **Sin alinear.** Se usan para todas las fotos los puntos medios de las de validación. **Mover cada foto** les suma un
   desplazamiento normal distinto en cada foto.

La vista muestra una zona de 64 × 64 de cada foto. Una cara muy descentrada puede tener algún punto fuera, pero el
cálculo usa la foto reducida completa.

## Caso comprobable a mano

**Coordenadas.** El centro de un píxel está a medio píxel de su borde. Al reducir 5 veces

```text
x′ = (x + 0,5) / 5 − 0,5
```

El píxel 2 es el centro de la primera celda y pasa a 0. El 7 pasa a 1 y el 12, a 2.

**Reparto.** Las personas 0, 1, 2 y 3 se alternan. La 0 y la 2 fijan el umbral, y la 1 y la 3 miden. Si los ojos
izquierdos de la 0 y la 2 están en x = 30 y x = 32, el punto medio es 31.

La [prueba](../tests/test_face_photos.py) repite estas cuentas con dibujos guardados en el mismo formato. Ninguna prueba
necesita MUCT.

La [21D](red-rostros.md) usa estas fotos para que una red aprenda a compararlas.

## Límites

- Las fotos de una persona son de la misma sesión. No se mide el paso del tiempo, el peinado ni la ropa. Con fotos de
  días distintos los errores serían mayores.
- Los puntos se marcaron a mano. Encontrarlos en una foto es otro problema.
- Todas las fotos son de frente y de una sola universidad. Los porcentajes no representan a otras poblaciones.
- El recorte incluye algo de fondo y de pelo, que también pueden ayudar a reconocer.
- Las personas 247 y 248 son gemelas. Con las 276 quedan en partes distintas y no se comparan entre sí.
- No debe usarse para decidir sobre personas.

```sh
python -B -m unittest discover -s tests -p 'test_face_photos*.py' -v
```
