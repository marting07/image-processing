# Guía de contribución

Lee [la hoja de ruta](ROADMAP.md) y [la arquitectura](docs/arquitectura.md)
antes de modificar el laboratorio.

## Desarrollo

1. Parte de una rama `codex/` desde `main` actualizada y conserva el trabajo local.
2. Limita la entrega a un cambio comprobable. Actualiza la guía correspondiente con la ecuación, las decisiones numéricas, un caso pequeño y su prueba.
3. Usa Python 3.13 y el entorno descrito en el [README](README.md). Ejecuta `python -B -m unittest discover -s tests -v` y `git diff --check`. Confirma que se ejecutaron pruebas reales.
4. Revisa el contenido preparado, firma los commits y abre una PR en borrador con alcance, evidencia y limitaciones.
5. Antes de integrar, verifica `unittest` y revisa la trazabilidad sobre la última revisión de la PR. Espera autorización explícita del propietario. Respeta las protecciones de ramas y etiquetas.

## Trazabilidad en cada PR

- Contrasta el cambio completo con la [matriz de Calderón](docs/trazabilidad-calderon.md#seguimiento-por-pr), incluidos los ejemplos, las adaptaciones y los apartados afectados indirectamente.
- Actualiza la matriz **en la misma PR** para cada apartado trabajado. Registra el estado, los enlaces a la implementación, las pruebas y el experimento reproducible, los resultados observados y lo pendiente. Para teoría, enlaza la derivación y su comprobación.
- Si ningún apartado cambia, explica el motivo en la descripción de la PR y conserva la cobertura. Esta revisión también se aplica a PR abiertas antes de introducir la plantilla.
- Antes de integrar, coteja la descripción y la matriz con el diff final. Comprueba los enlaces, los resultados y los criterios de cierre. Corrige las omisiones en la propia PR y conserva como parcial todo apartado con requisitos sin verificar.

## Límites del código

- Mantén el motor independiente de Qt, archivos, dispositivos y estado de sesión.
- Usa NumPy para matrices, tipos, copias e índices. Escribe los recorridos, acumulaciones y métodos matemáticos a mano. Las pruebas pueden comparar arreglos con `numpy.testing`.
- Distingue el original, la entrada activa y el resultado. Solo una acción explícita puede promover el último resultado completo y vigente.
- Usa datos sintéticos en pruebas. Revisa [la política de seguridad](SECURITY.md) antes de añadir muestras o registros.
