# Etapa 18B · Segmentación por corte mínimo

Abre **Lena → Visión II → Segmentación por clases → Corte mínimo 18B…** y elige **Regiones conocidas**.
En la [18A](clases-histograma.md) quedaban motas porque cada píxel se decidía solo. ¿Cuántos de esos
errores se corrigen si cada píxel también mira a sus vecinos?

Es la segunda entrega de la [etapa 18](clases-histograma.md#entregas-de-la-etapa).

## Cinco experimentos

Elige **Regiones conocidas** con cuatro clases, λ = 2, sin contraste y 4 vecinos.

1. **Los vecinos ayudan.** Con ruido 12 la mezcla de 18A deja 1249 píxeles equivocados y un IoU medio de
   0,909. Con el corte quedan 22 y el IoU sube a 0,999.
2. **ICM se atasca.** Sube el ruido a 20 y elige **Parámetros · Verdaderos**. Sin vecinos el IoU es
   0,669, con ICM 0,951 y con el corte 0,986. El corte también encuentra una energía menor.
3. **El peso λ.** Con λ = 1 el corte da 0,957 y con λ = 4, 0,987. Con λ = 20 desaparece una clase entera
   y el IoU baja a 0,722.
4. **Un modelo malo no se arregla.** Con ruido 20 vuelve a **Mezcla 18A**. El IoU se queda en 0,652. El
   corte minimiza bien una energía que describe mal las clases.
5. **Ocho vecinos.** Con ruido 20, parámetros verdaderos y λ = 2, pasar de 4 a 8 vecinos baja los
   errores de 334 a 274. La frontera depende menos de los ejes de la imagen.

En el segundo experimento la respuesta correcta cuesta 337 020 y el corte, 336 731. El mínimo de la
energía no es la segmentación verdadera, solo la mejor según este modelo.

## La energía

```text
E(L) = Σ D(p, Lₚ) + λ Σ w(p, q) [Lₚ ≠ L_q]
D(p, k) = −ln(πₖ N(v; μₖ, σₖ))
```

El primer término es el costo de cada clase según la 18A. El segundo cobra cada par de vecinos con
clases distintas. Con 8 vecinos el peso de una diagonal se divide entre √2. Con **Contraste σ** activo,
w = exp(−(vₚ − v_q)² / 2σ²) y la frontera sale más barata donde cambia el nivel. En esta escena el ruido
también cambia el nivel, así que con σ = 30 el IoU baja a 0,931.

## Del plano al grafo

Con dos clases cada píxel es un nodo. Se añaden una fuente y un sumidero, y cada corte que los separa
corresponde a una segmentación con el mismo costo, salvo una constante. El
corte de menor costo es entonces el mínimo exacto de la energía.

El corte mínimo cuesta lo mismo que el flujo máximo. El
[motor](../image_processing/operations/max_flow.py) usa el método de
[Boykov y Kolmogorov (2004)](https://doi.org/10.1109/TPAMI.2004.60), con un árbol que crece desde la
fuente y otro desde el sumidero.

1. **Crecer.** Cada árbol se extiende por arcos con capacidad libre hasta que los dos se tocan.
2. **Aumentar.** Se envía por el camino todo el flujo que cabe. Los arcos llenos dejan nodos huérfanos.
3. **Adoptar.** Cada huérfano busca otro padre en su árbol o queda libre.

Al terminar, los nodos del árbol de la fuente forman un lado del corte.

## Más de dos clases

Con tres o más clases encontrar el mínimo es un problema NP-difícil. La expansión alfa de
[Boykov, Veksler y Zabih (2001)](https://doi.org/10.1109/34.969114) elige una clase α y resuelve con un
corte qué píxeles deben cambiar a ella. Repite con cada clase hasta que ninguna mejora la energía. Si
los costos no son negativos y no hay contraste, el resultado cuesta como máximo el doble del mínimo.

[ICM (Besag, 1986)](https://doi.org/10.1111/j.2517-6161.1986.tb01412.x) cambia un píxel cada vez. Es más
simple, pero se detiene en cuanto ningún cambio aislado ayuda.

## Caso comprobable a mano

- **Flujo.** De la fuente a un nodo caben 4, del otro nodo al sumidero 3 y entre los dos 2. El flujo
  máximo es 2, igual que el corte del arco central.
- **ICM y corte.** Cuatro píxeles en fila tienen costos (0, 5), (1, 0), (1, 0) y (0, 5) para las clases 0
  y 1, con λ = 2. Sin vecinos queda 0110, con dos fronteras y energía 4. Si ICM cambia un píxel central,
  la frontera solo se mueve y el costo sube a 5, así que se detiene. El corte cambia los dos a la vez y
  llega a 0000, con energía 2.

La [prueba](../tests/test_graph_cut.py) comprueba estos valores y compara el corte con todas las
particiones de 120 grafos pequeños.

## Límites

- λ no se deduce de la imagen. Un valor alto borra los objetos pequeños.
- La calidad depende de las clases de entrada. La [unión de regiones](union-regiones.md) no las necesita
  para formar las regiones.
- Con más de dos clases no se asegura el mínimo global.
- Se procesan hasta 256 × 256 píxeles según el [encuadre](fotografias.md#encuadre). El resultado no se encadena.

```sh
python -B -m unittest discover -s tests -p 'test_graph_cut*.py' -v
QT_QPA_PLATFORM=offscreen python -B -m validation.reference
```
