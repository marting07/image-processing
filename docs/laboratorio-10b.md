# Etapa 10B · Revalidación del registro

¿Cómo saber que el ajuste encontró el movimiento y no solo una diferencia
pequeña? Esta práctica revisa el [registro de la etapa 10](registro.md),
apartado 8.1 de Calderón, con las [derivadas de 7D](derivadas-7d.md).
Comprueba el jacobiano, el error en las esquinas, la convergencia y la
falta de textura. El estimador conserva su código.

## Práctica con Lena

1. Abre Lena y entra en **Experimentos → Registro**. El primer ejemplo
   desplaza (5, −3), gira 1,5° y amplía ambos ejes al 101 %. Anota el error de
   esquinas y los RMSE.
2. Repite con **Gauss–Newton** y abre **Ver matriz e iteraciones…**. Compara
   los últimos cambios del nivel 0 con el umbral de 0,01 px.
3. Deja giro y cizalla en cero y ambas escalas en 100 %. Prueba Δx = 20
   y después 32, el máximo del control. Mira cómo baja el área común.
4. Elige **Generar patrón → Barras RGB** y vuelve a registrar.
   El ajuste debe avisar de rango insuficiente.

## Jacobiano

Sea q = P(x, y) la posición en la móvil. Con X = x − cₓ e Y = y − cᵧ, un
incremento δ mueve q a (u + δ₀X + δ₁Y + δ₂, v + δ₃X + δ₄Y + δ₅). La regla
de la cadena da

```text
∂r/∂δ = (gₓ X, gₓ Y, gₓ, gᵧ X, gᵧ Y, gᵧ)
```

La interpolación bilineal y la diferencia central son exactas sobre
I₂ = 20 + 2u − 3v + 0,25uv. Por eso el jacobiano debe coincidir con las
diferencias finitas del residuo, salvo redondeo. La prueba usa una matriz
distinta de la identidad y calcula el residuo sin llamar al estimador.
En una imagen general gₓ y gᵧ son aproximaciones a un píxel de distancia y
el descenso solo se acepta si baja el error medido.

### Contraste con las páginas 175 a 179

El modelo 8.45, el error 8.46, la aproximación del Hessiano y el inicio en
la identidad coinciden con el estimador. Hay tres detalles de los apuntes que
conviene leer con cuidado.

- **Orden de c y r.** La lista de derivadas de la página 177 asigna r a p₀ y c
  a p₁. De ĉ = c p₀ + r p₁ + p₂ se obtiene lo contrario, como en la matriz de
  coordenadas que aparece después en esa página. Además, p₀, p₁ y p₂ solo mueven ĉ,
  así que multiplican a ∂I₂/∂ĉ, y los otros tres a ∂I₂/∂r̂. El vector gradiente
  impreso lleva el orden inverso. La prueba con diferencias finitas confirma la
  versión usada aquí, con gₓ = ∂I₂/∂ĉ y gᵧ = ∂I₂/∂r̂.
- **Signo en Levenberg–Marquardt.** La página 178 escribe (H + μ)δ = ∇E. Con la
  actualización P + δ falta el signo negativo que sí aparece en Gauss–Newton.
  Sin él, el paso aumenta el error.
- **Escala.** Los apuntes usan E = Σ r² y arrastran un factor 2 que se cancela en
  Gauss–Newton. Aquí se usa ½ Σ r² y se amortigua con λ diag(H) en lugar de μ,
  para tratar por igual parámetros de escalas distintas.

## Controles reproducibles

```sh
python -B -m unittest tests.test_registration_10b -v
```

Las [ocho pruebas](../tests/test_registration_10b.py) usan datos sintéticos.
La textura mide 103 × 81 y ambos métodos usan hasta 20 iteraciones por nivel.

| Control | Esperado | Observado |
| --- | --- | --- |
| JᵀJ y Jᵀr frente a diferencias finitas, 24 × 22 muestras | Igualdad con tolerancia relativa 10⁻⁸ | Cumple |
| JᵀJ y Jᵀr con Dx y Dy de 7D, en la identidad | Igualdad con tolerancia relativa 10⁻¹² | Cumple |
| Incremento centrado en las cuatro esquinas | Distancia menor que 10⁻¹² px | Cumple |
| Error de esquinas si se estima la identidad y la verdad es (3, 4) | 5 px | 5 px |
| Igual, con escala X 110 % y Δx = 1 | 0,1 · 51 + 1 = 6,1 px | 6,1 px |
| Movimiento combinado, error inicial 4,243 px | Menor que 0,02 px y último cambio menor que 0,01 px | 0,01014 px con ambos métodos |
| Δx = 12 | Menor que 0,01 px | Menor que 10⁻⁵ px |
| Δx = 16 | Mínimo local | 29,14 px con GN y 29,02 px con LM, sin descenso |
| Franjas diagonales, con gₓ = gᵧ | Rango insuficiente | Rango insuficiente |
| Franjas verticales con ruido independiente, σ = 1 | El rango no basta para detectarlas | RMSE 1,31 y esquinas a 25,0 px con GN y 24,9 px con LM |

Las pruebas anteriores no detectaban cuatro errores introducidos a propósito.
Eran un centro desplazado medio píxel, gₓ al doble, gᵧ con diferencia hacia
delante y una traslación sin compensar cᵧ. Las nuevas detectan los cuatro.

## Lena de 512 × 512 en gris

Mediciones locales con la [copia de Lena](../README.md#ejecutar-el-laboratorio),
que permanece fuera del repositorio. Se usan `prepare` y `estimate` del
[laboratorio](../image_processing/lab/registration.py) con 20 iteraciones.
Cada celda doble muestra Gauss–Newton / Levenberg–Marquardt.

| Movimiento | Esquinas inicial (px) | Esquinas final (px) | RMSE final | Área común (%) |
| --- | ---: | ---: | ---: | ---: |
| (4, −3) | 5,00 | 0,0001 / 0,0001 | 0,0002 / 0,0002 | 97,1 |
| (5, −3), 1,5°, 101 % en ambos ejes | 15,35 | 0,083 / 0,081 | 3,094 / 3,094 | 95,8 |
| (2,5, −1,75), 1,5°, 101 % en X, 98 % en Y, cizalla 1° | 13,73 | 0,075 / 0,075 | 3,164 / 3,165 | 96,4 |
| Δx = 20 | 20,00 | 0,0000 / 0,0000 | 0,0000 / 0,0000 | 91,8 |
| Δx = 40 | 40,00 | 0,0000 / 0,0000 | 0,0000 / 0,0000 | 84,0 |
| Δx = 80 | 80,00 | **119,1 / 128,4** | 43,73 / 43,96 | 63,8 / 63,4 |
| Giro de 10° | 62,98 | 0,091 / 0,091 | 3,201 / 3,201 | 87,1 |
| Giro de 20° | 125,49 | 0,109 / 0,119 | 3,241 / 3,241 | 81,5 |

El RMSE cercano a 3 en los giros procede de interpolar y cuantizar la móvil,
ya que las esquinas quedan a poco más de 0,1 px o menos. Los casos Δx = 40,
Δx = 80 y giro de 20° superan los límites del diálogo, ±32 px y ±10°.

En el segundo caso, partiendo de la identidad, Jᵀr y las diferencias centrales
de E con la imagen real forman un coseno de 0,99996. La norma de la
diferencia es el 1,2 % de la numérica. Las componentes pequeñas se apartan
más, hasta un 59 % en δ₅, porque la fotografía no es bilineal
entre píxeles y el paso de prueba es finito.

## Qué indica cada medida

- **Motivo de parada.** Con Δx = 80 ambos métodos terminan por cambio inferior
  a 0,01 px lejos de la solución. El motivo describe el último paso.
- **RMSE.** Con franjas y ruido puede ser bajo aunque el movimiento a lo largo
  de las franjas sea arbitrario. Solo mide parecido de intensidades.
- **Rango.** Detecta direcciones sin ninguna variación. El escalado de la
  diagonal hace que un ruido débil parezca información suficiente.
- **Esquinas.** Mide el movimiento, pero necesita conocer la verdad. En pares
  reales conviene revisar la diferencia visual, el área común y la textura.
