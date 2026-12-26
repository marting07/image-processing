# Etapa 21B · Identificación en una galería

Abre **Lena → Visión II → Rostros sintéticos** (Ctrl+Shift+F) y pulsa **Galería 21B…**. La [21A](rostros.md)
preguntaba si dos fotos son de la misma persona. Aquí la pregunta es quién es, entre las personas inscritas, y la
respuesta también puede ser nadie.

Los rostros son los mismos dibujos de la 21A. La práctica no acepta fotografías.

## Cinco experimentos

Empieza con 20 inscritos, 2 fotos de cada uno, 40 caras propias, 5 % admitido y error de los puntos 0,5 px. La primera
apertura tarda unos 12 segundos.

1. **Encontrar no es reconocer.** Con las caras propias ponderadas la persona más parecida es la correcta en el 95 % de
   las consultas. Con el umbral solo se da el nombre correcto en el 55 %. El resto se pierde para no aceptar a las
   personas ausentes. Busca los marcos naranjas.
2. **Más fotos.** Con 1 foto por persona la primera es correcta en el 90 % y se nombra bien el 50 %.
3. **Menos inscritos.** Con 10 se nombra bien el 73 % y con 5, el 93 %. Cuantas más personas hay en la galería, más fácil
   es que una se parezca a alguien ausente, y el umbral tiene que bajar.
4. **El umbral.** Al admitir 20 % se nombra bien el 87 %, pero se acepta el 37 % de las consultas ausentes. Con 0 % no se
   acepta ninguna y se nombra bien el 43 %.
5. **Describir con menos.** El recorte completo tiene 1024 números y pone primero a la persona correcta en el 93 %. Con
   10 caras propias se llega al 87 % y con 40, al 92 %. Al ponderarlas, 10 dan 93 % y 40, 95 %.

Con los puntos exactos y las caras ponderadas, la primera persona es siempre la correcta y se nombra bien el 97 %.

## Personas y consultas

| Parte | Personas | Fotos de cada una | Uso |
| --- | --- | --- | --- |
| Enseñanza | 30 | 4 | Caras propias y su ponderación |
| Validación | 40 | 5 | Fijar el umbral |
| Prueba | Otras 40 | 5 | Medir |

En validación y en prueba, 20 personas se pueden inscribir y 20 siempre están ausentes. Las dos primeras fotos son
para la inscripción y las otras tres, consultas. Ninguna persona está en dos partes.

## Método

Cada foto se alinea por los ojos y la boca, se suaviza y se corrige como en la 21A.

### Caras propias

Un recorte es un punto con 1024 coordenadas. Las [componentes
principales](../image_processing/operations/principal_components.py) son las direcciones en las que más varían las fotos
de enseñanza. Vistas como imagen se llaman caras propias. Cada foto se describe con sus coordenadas en las primeras.

Con las 120 fotos centradas por filas en X, la matriz XᵀX sería de 1024 × 1024. Se usa XXᵀ, que es de 120 × 120.

```text
X Xᵀ w = λ w        e = Xᵀ w / √λ        coordenada = e · (recorte − media)
```

Si se multiplica la primera ecuación por Xᵀ se ve que e es autovector de XᵀX con el mismo λ. La varianza en esa
dirección es λ/120. Las primeras 40 reúnen el 99 % de la varianza.

Los autovectores de XXᵀ se obtienen con el método de Jacobi. Cada giro anula un par de elementos fuera de la diagonal.
Se repite hasta que lo que queda fuera es despreciable.

### Ponderar

Algunas direcciones cambian mucho entre fotos de una misma persona, por la sonrisa o por un punto mal marcado. Cada
coordenada se divide entre su desviación dentro de cada persona

```text
s² = Σ (coordenada − media de su persona)² / (120 − 30)
```

Así pesa menos lo que varía sin que cambie la persona.

### Decidir

Cada inscrito cuenta con su foto más cercana. Se propone la persona a menor distancia y se acepta si esa distancia es
menor que el umbral. El umbral es el mayor que acepta como mucho el porcentaje admitido de consultas ausentes de
validación.

| Marco | Consulta | Respuesta |
| --- | --- | --- |
| Verde | Inscrita | Su nombre |
| Naranja | Inscrita | Nadie |
| Rojo | Inscrita o ausente | El nombre de otra persona |
| Gris | Ausente | Nadie |

## Caso comprobable a mano

**Jacobi.** La matriz 2, 1 / 1, 2 tiene elementos iguales en la diagonal y necesita un giro de 45°. Los autovalores son 3
y 1, con autovectores (1, 1)/√2 y (1, −1)/√2.

**Componentes.** Los puntos (0, 0), (2, 2) y (4, 4) tienen media (2, 2). Centrados son (−2, −2), (0, 0) y (2, 2).
XXᵀ tiene un solo autovalor no nulo, 16. El eje es (1, 1)/√2, la varianza 16/3 y las coordenadas −2√2, 0 y 2√2, salvo
el signo.

**Galería.** Con descripciones de un solo número, A está inscrita en 0 y B en 10 y 7. La consulta 8 está a 8 de A y a 1
de B. Se propone B y solo se acepta si el umbral es mayor que 1.

La [prueba](../tests/test_face_identification.py) repite estas cuentas.

## Límites

- Son dibujos de frente. Los porcentajes comparan métodos y no predicen nada sobre personas reales.
- Con 60 consultas de cada tipo, una equivale a 1,7 puntos. Las diferencias pequeñas entre métodos no son concluyentes.
- Las fotos de inscripción y las consultas se hacen en las mismas condiciones. En la realidad pasan meses entre unas y
  otras.
- El umbral depende del tamaño de la galería. Si se inscribe a más gente hay que volver a fijarlo.
- No debe usarse para decidir sobre personas.

```sh
python -B -m unittest discover -s tests -p 'test_face_identification*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
