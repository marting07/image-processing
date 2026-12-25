# Etapa 17A · Registro afín y proyectivo

Abre **Lena → Visión II → Registro proyectivo** (Ctrl+B). La móvil es la referencia vista con
algo de perspectiva. El laboratorio ajusta tres modelos al mismo par. ¿Cuál acierta en los
puntos que no se usaron para ajustar?

La [etapa 10](registro.md) estimó una matriz afín, que conserva las rectas paralelas. Al
fotografiar un plano desde otro ángulo las paralelas pueden converger. Hace falta una
homografía, con dos parámetros más.

## Entregas de la etapa

La etapa 17 desarrolla la unidad 4 de [Visión II](temario.md#visión-computacional-ii).

| Entrega | Tema | Estado |
| --- | --- | --- |
| 17A | Traslación, modelo afín y homografía, con puntos de control | Esta práctica |
| 17B | Deformación no paramétrica | [Práctica no paramétrica](registro-no-parametrico.md) |
| 17C | Panorámica con los dos registros | [Práctica de panorámica](panoramica.md) |

## Cinco experimentos

Elige **Escena conocida** con **Ruido σ** en 0. Deja Δx = 6, Δy = −4, giro 3°, escala 100 %,
perspectiva 10 % y 5 %, tres niveles y 30 iteraciones. Antes de alinear, el error medio en los
25 puntos de control es 8,029 px.

1. **Tres modelos.** La traslación deja 5,216 px, el afín 4,098 px y el proyectivo 0,008 px.
   Cambia **Ver modelo** y busca en la diferencia los bordes que no coinciden.
2. **Sin perspectiva.** Pon ambas perspectivas en 0. El afín y el proyectivo dejan 0,016 px.
   Los dos parámetros añadidos ya no aportan nada.
3. **Más parámetros con ruido.** Deja solo la traslación, con giro y perspectivas en 0, y sube
   el ruido a 20. El afín tiene un RMSE menor que la traslación, 27,18 frente a 27,51, y sin
   embargo su error de control es mayor, 0,072 frente a 0,040 px. Ha ajustado parte del ruido.
4. **Ruido con perspectiva.** Vuelve al primer caso con ruido 20. El proyectivo deja 0,053 px
   aunque el RMSE sea 24,24.
5. **Movimiento grande.** Sin ruido, prueba (12, −12), giro 8°, escala 110 % y perspectivas de
   10 %. El proyectivo deja 0,017 px con tres niveles y 11 pasos. Con un nivel llega al mismo
   error en 27.

## Puntos de control

Son 25 puntos repartidos por la referencia. Su destino se conoce porque la simulación genera la
matriz. El método nunca los recibe. Los que salen de la móvil no se miden.

El RMSE de brillo mide el ajuste sobre los mismos datos que se usaron para ajustar, así que casi
siempre baja al añadir parámetros. El error en los puntos reservados mide si la transformación es
la correcta. El experimento 3 muestra que pueden ordenar los modelos al revés.

## La homografía

```text
u = (a x + b y + c) / (g x + h y + 1)
v = (d x + e y + f) / (g x + h y + 1)
```

Con g = h = 0 queda el modelo afín. La traslación solo usa c y f. Un control de perspectiva del
10 % hace que el divisor valga 1,1 en el borde derecho y 0,9 en el izquierdo.

## Composición inversa

Se busca H tal que I₂(Hx) ≈ I₁(x). En cada paso se plantea un cambio pequeño W(δ) sobre la
**referencia** y se aplica al revés sobre H. Es la formulación de
[Baker y Matthews](https://www.ri.cmu.edu/publications/lucas-kanade-20-years-on-a-unifying-framework).

```text
E(δ) = Σ (I₁(W(x; δ)) − I₂(Hx))²
r = I₂(Hx) − I₁(x)
(Σ JᵀJ) δ = Σ Jᵀ r
H ← H W(δ)⁻¹
```

El gradiente se toma en la referencia, que no cambia. Por eso J se calcula una vez por nivel. Con
X e Y centradas y divididas por la mitad del lado mayor, y el gradiente expresado en esas mismas
unidades, cada píxel aporta

```text
s = gx X + gy Y
J = (gx X, gx Y, gx, gy X, gy Y, gy, −s X, −s Y)
```

Los otros modelos usan solo sus columnas. El sistema se resuelve con el Cholesky de la
[etapa 10](registro.md), que ahora admite otro número de parámetros.

## Decisiones numéricas

- Se parte de la identidad en el nivel más grueso. Al bajar de nivel c y f se duplican y g y h se
  dividen entre dos.
- Se acepta un paso solo si reduce el RMSE del nivel. Si no, la amortiguación de
  Levenberg–Marquardt se multiplica por diez, hasta ocho intentos.
- Cada candidato usa las muestras que caen dentro de la móvil. Deben ser al menos la mitad.
- Se detiene cuando las cuatro esquinas se mueven menos de 0,01 px o cuando ningún intento baja
  el error.

## Caso comprobable a mano

Una rampa I₁(x) = 10x avanza 2 píxeles y queda I₂(x) = 10x − 20. Se parte de H = identidad y solo
se busca la traslación en x.

- El residuo es I₂(x) − I₁(x) = −20 y J = 10 en todos los píxeles.
- δ = 10 · (−20) / 10² = −2.
- W(δ) resta 2, su inversa suma 2 y H queda como una traslación de +2.

Para la perspectiva, toma g = 0,5 en coordenadas centradas. El punto X = 1 pasa a
1 / 1,5 = 0,667 y X = −1 pasa a −1 / 0,5 = −2. Un lado se encoge y el otro se estira. La
[prueba](../tests/test_parametric_registration.py) comprueba ambos cálculos.

## Tus propias imágenes

**Abrir dos fotogramas…** usa el centro en gris de dos archivos del mismo tamaño, de hasta
256 × 256. La primera por nombre es la referencia. Conviene una escena plana, como un cartel o una
página, o una cámara que solo gira. Sin un movimiento conocido solo se muestra el RMSE.

## Límites

- Una homografía es exacta para un plano o para una cámara que gira sin desplazarse. Con objetos a
  distinta profundidad no basta.
- Los cambios de luz aumentan el residuo y pueden desviar el ajuste.
- Se necesita textura en más de una dirección. Una imagen lisa produce un error de rango.
- El descenso puede terminar en un mínimo local si el movimiento es grande.
- La simulación recorta 32 píxeles por lado. Si el movimiento deja entrar el exterior negro, un
  aviso lo indica. El resultado no se encadena.

```sh
python -B -m unittest discover -s tests -p 'test_parametric_registration*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
