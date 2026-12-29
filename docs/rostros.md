# Etapa 21A · Verificación de rostros sintéticos

Abre **Lena → Visión II → Rostros sintéticos** (Ctrl+Shift+F). ¿Son dos fotos de la misma persona? La práctica no
pregunta quién es. Solo compara parejas y responde sí o no.

Los rostros son dibujos generados con semillas fijas. No representan a nadie, y la práctica no acepta fotografías. La
[21C](fotos-reales.md) repite la verificación con un corpus de voluntarios.

## Entregas de la etapa

| Entrega | Tema | Estado |
| --- | --- | --- |
| 21A | Verificar parejas | Esta práctica |
| 21B | [Identificar en una galería](galeria.md) y rechazar desconocidos | Completa |
| 21C | [Verificar con fotografías reales](fotos-reales.md), leídas de una carpeta local | Completa |
| 21D | [Aprender a comparar](red-rostros.md) con una red pequeña | Completa |

## Cinco experimentos

Empieza con ruido 5, luz lateral 40 %, error de los puntos 0,5 px, 1 % admitido, corrección completa y suavizado 2.

1. **Alinear.** Sin alinear se rechaza el 85,8 % de las parejas de la misma persona. Por los ojos baja a 40,8 % y por
   los ojos y la boca, a 21,7 %. Los tres aceptan alrededor de 1,7 % de las parejas distintas.
2. **Marcar mejor.** Con error 0 los ojos y la boca rechazan 0,8 %. Con 1 px rechazan 55,0 %. Los ojos están a unos
   16 píxeles, así que un píxel ya gira y escala el recorte.
3. **La luz.** Con error 0 cambia **Intensidad**. Sin corregir se rechaza 80,0 % y con media y contraste, 56,7 %. Al
   restar además un plano queda en 0,8 %.
4. **El umbral.** Vuelve a error 0,5. Si se admite 5 %, los rechazos bajan a 10,0 % y las falsas aceptaciones suben a
   5,7 %. Si se admite 0 %, no se acepta a nadie distinto y se rechaza 59,2 %. Ningún umbral elimina los dos errores.
5. **Suavizar.** Sin suavizado se rechaza 30,8 % y con 2 pasadas, 21,7 %. Un recorte menos nítido tolera mejor un
   punto mal marcado. Con 6 pasadas da 23,3 %.

## Las personas y las fotos

Una [persona](../image_processing/lab/faces.py) son 17 números, como el ancho de la cara, la separación de los ojos o el
tono del pelo. Entre dos fotos cambian el giro hasta 14°, el tamaño, la posición, la sonrisa, la apertura de la boca, la
luz y el ruido.

| Parte | Personas | Fotos | Uso |
| --- | --- | --- | --- |
| Validación | 20 | 80 | Fijar el umbral |
| Prueba | Otras 20 | 80 | Medir |

Cada parte tiene 120 parejas de la misma persona y 3040 de personas distintas. Todas las fotos de una persona están
en la misma parte.

## Método

1. **Puntos.** Se conocen los centros de los ojos y de la boca. Un error normal imita una marca imprecisa.
2. **Semejanza.** El [ajuste](../image_processing/operations/point_models.py) busca el giro, la escala y la traslación
   que llevan los puntos del recorte a los de la foto. Con coordenadas medidas desde el centro de los puntos

   ```text
   a = Σ (x·u + y·v) / Σ (x² + y²)        b = Σ (x·v − y·u) / Σ (x² + y²)
   u = a x − b y                          v = b x + a y
   ```

   Con dos puntos es exacto. Con tres reparte el error por mínimos cuadrados.
3. **Recorte.** Se leen 32 × 32 valores con interpolación bilineal. Fuera de la foto se repite el borde.
4. **Suavizado.** Cada pasada aplica [1, 2, 1] / 4 en los dos ejes.
5. **Luz.** Se resta el plano gₓx + g_y y que mejor ajusta el [recorte](../image_processing/operations/face_patch.py).
   Después se resta la media y se divide entre la norma.
6. **Decisión.** Se acepta la pareja si su distancia euclidiana es [menor que el
   umbral](../image_processing/operations/verification.py).

Para dos recortes normalizados d² = 2 − 2r, donde r es su correlación. Una distancia de 0 es r = 1 y una de 1,41 es
r = 0.

### El umbral

Es el mayor valor que acepta como mucho el porcentaje admitido de parejas distintas de validación. Las personas de
prueba no intervienen, así que su porcentaje puede salir distinto. Con 1 % admitido se acepta 1,7 % en prueba.

- **Falsa aceptación.** Dos personas distintas se toman por la misma.
- **Falso rechazo.** Dos fotos de la misma persona se toman por distintas.

Las curvas muestran los dos errores en prueba para cada umbral.

## Caso comprobable a mano

**Semejanza.** Los puntos (0, 0) y (2, 0) deben caer en (1, 1) y (1, 3). Desde sus centros son (∓1, 0) y (0, ∓1), así que
a = 0 y b = 1. Es un giro de 90°, y (x, y) pasa a (1 − y, 1 + x).

**Plano.** Los valores 1, 2 / 3, 4 crecen 1 por columna y 2 por fila. Al restar el plano queda 2,5 en los cuatro.

**Umbral.** Las parejas distintas están a 0,4, 0,5, 0,7 y 0,9, y las de la misma persona a 0,2, 0,3 y 0,6. Si se admite
25 %, el umbral es 0,5. Se acepta la de 0,4 y se rechaza la de 0,6. Los errores son 1/4 y 1/3.

La [prueba](../tests/test_face_verification.py) repite estas cuentas.

## Límites

- Un dibujo es mucho más simple que un rostro. Los porcentajes comparan métodos entre sí y no predicen nada sobre
  personas reales.
- Los rostros siempre están de frente. No hay perfiles, gafas, sombras duras, edad ni cambios de peinado.
- Los puntos vienen del dibujo. Encontrar los ojos en una foto es otro problema.
- Con 120 parejas de la misma persona, una pareja equivale a 0,8 puntos. Las diferencias pequeñas no son concluyentes.
- No debe usarse para decidir sobre personas.

```sh
python -B -m unittest discover -s tests -p 'test_face_verification*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
