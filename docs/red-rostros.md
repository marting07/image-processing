# Etapa 21D · Una red que compara rostros

Abre **Lena → Visión II → Rostros sintéticos** (Ctrl+Shift+F) y pulsa **Red 21D…**. La [21A](rostros.md) y la
[21C](fotos-reales.md) miden la distancia entre dos recortes con una regla fija. Aquí una red pequeña aprende qué mirar
para que dos fotos de la misma persona queden cerca y dos de personas distintas, lejos.

Empieza con dibujos. Con **Fotos de MUCT** usa la misma carpeta local que la 21C, que no se copia ni se envía.

## Cinco experimentos

Empieza con 32 salidas, sin capa oculta, margen 1,0 y 1 % admitido. Los porcentajes son parejas de la misma persona
rechazadas en prueba.

1. **Aprender con dibujos.** Con 160 personas el recorte completo rechaza el 37,9 %, las caras propias ponderadas el
   27,9 % y la red, el 9,6 %. Las tres aceptan alrededor de 1 % de las parejas distintas.
2. **Aprender con fotos.** Cambia a **Fotos de MUCT** y 276 personas. El recorte completo rechaza el 29,8 %, las caras
   propias el 25,3 % y la red, el 6,5 %. La primera apertura tarda cerca de un minuto y medio.
3. **Más neuronas no es mejor.** Con las fotos añade una capa oculta de 32. El rechazo sube a 10,1 % en prueba y de
   9,6 % a 18,4 % en validación.
4. **Memorizar.** Mira la curva por época. Con las personas que enseñan el rechazo llega a 0 %, y con las de validación
   deja de bajar y oscila. Por eso se conserva la mejor época de validación y no la última.
5. **Describir con menos.** Con las fotos y sin capa oculta, 16 salidas rechazan el 7,4 % y 8, el 8,9 %. El recorte
   completo tiene 1024 números.

## Personas

La mitad de las personas mide y nunca interviene antes. De la otra mitad, una de cada tres fija el umbral y elige la
época, y las otras enseñan.

| Rostros | Enseñan | Validan | Miden |
| --- | --- | --- | --- |
| Dibujos, 160 personas con 3 fotos | 53 personas, 159 fotos | 27 y 81 | 80 y 240 |
| MUCT, 276 personas | 92 personas, 250 fotos | 46 y 126 | 138 y 375 |

Las personas que miden en MUCT son las mismas que en la 21C con 276. Los dibujos llevan un error de 0,5 px en los puntos
para imitar una marca a mano.

## Método

Cada foto se alinea por los ojos y la boca, se suaviza y se corrige como en la 21A. La red recibe el recorte a la mitad
de tamaño, 16 × 16, con norma 1.

### Dos fotos y una sola red

Las dos fotos de una pareja pasan por la [misma red](../image_processing/operations/siamese.py), con los mismos pesos.
Se llama red siamesa. Cada foto x queda descrita por un punto z de norma 1.

```text
s = W x + b        z = s / |s|        d = |z₁ − z₂|
```

Con capa oculta x pasa antes por otras 32 neuronas con ReLU, como en el [perceptrón](perceptron.md). Sin ella la red
tiene 32 · 257 = 8224 pesos.

La red no tiene una salida por persona. Por eso sirve para personas que nunca vio.

### Pérdida de contraste

```text
misma persona        d² / 2
personas distintas   max(0, margen − d)² / 2
```

La primera acerca. La segunda separa solo a las parejas que están dentro del margen. Cada tipo se promedia aparte,
porque las parejas distintas son muchas más.

### Gradientes

La derivada de la pérdida respecto a z₁ es z₁ − z₂ para la misma persona y −(margen − d)(z₁ − z₂)/d para personas
distintas dentro del margen. La de z₂ es la opuesta. Llamando g a la suma de una foto, la normalización deja

```text
∂E/∂s = (g − (g · z) z) / |s|
```

Solo pasa la parte perpendicular a z, porque alargar s no mueve el punto. Desde ahí se sigue como en el perceptrón. Al
empezar se comparan las derivadas con diferencias finitas en una red de 4 neuronas con las mismas fotos.

### Entrenamiento

Cada paso usa todas las parejas de 16 personas y mueve los pesos con inercia, v ← 0,9 v + ∂E/∂w y w ← w − 0,3 v. Son 60
épocas. El umbral se fija con las personas de validación, igual para los tres métodos.

## Caso comprobable a mano

**Punto.** Las sumas s = (3, 4) tienen norma 5 y dan z = (0,6, 0,8).

**Pérdida.** Dos fotos de A están en 0 y 0,6, y una de B en 1. El margen es 0,7. La pareja de A aporta 0,6²/2 = 0,18. De
las otras, la que dista 1 no aporta y la que dista 0,4 aporta 0,3²/2 = 0,045. El total es 0,225. La foto de A en 0,6
recibe 0,6 + 0,3 = 0,9, y el descenso la aleja de B y la acerca a 0.

**Inercia.** Con peso 1, derivada 2, paso 0,1 e inercia 0,5 el peso pasa a 0,8. En el paso siguiente la velocidad es
0,5 · 2 + 2 = 3 y el peso, 0,5.

La [prueba](../tests/test_face_network.py) repite estas cuentas.

## Límites

- Con 250 fotos la red es pequeña a la fuerza. Los sistemas actuales se entrenan con millones de fotos.
- Hay una sola semilla y pocas parejas en validación. Diferencias de uno o dos puntos no son concluyentes.
- La mejora no se debe solo a que sea una red. En una exploración aparte, un método lineal clásico que usa todas las
  variaciones dentro de cada persona, y no solo una por coordenada, quedó igual de bien o mejor en MUCT.
- Las fotos de cada persona son de la misma sesión, como en la 21C. Con fotos de días distintos los errores serían
  mayores.
- No debe usarse para decidir sobre personas.

```sh
python -B -m unittest discover -s tests -p 'test_face_network*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
