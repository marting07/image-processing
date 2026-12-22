# Guía de contribución

Lee [la hoja de ruta](ROADMAP.md) y [la arquitectura](docs/arquitectura.md)
antes de modificar el laboratorio.

## Desarrollo

1. Parte de una rama `codex/` desde `main` actualizada y conserva el trabajo local.
2. Limita la entrega a un cambio comprobable. Actualiza la guía correspondiente con la ecuación, las decisiones numéricas, un caso pequeño y su prueba.
3. Usa Python 3.13 y el entorno descrito en el [README](README.md). Ejecuta `python -B -m unittest discover -s tests -v` y `git diff --check`. Confirma que se ejecutaron pruebas reales.
4. Revisa el contenido preparado, firma los commits y abre una PR en borrador con alcance, evidencia y limitaciones.
5. Verifica el resultado de `unittest` sobre la revisión vigente. Espera autorización explícita del propietario antes de integrar. Respeta las protecciones de ramas y etiquetas.

## Límites del código

- Mantén el motor independiente de Qt, archivos, dispositivos y estado de sesión.
- Usa NumPy para matrices, tipos, copias e índices. Escribe los recorridos, acumulaciones y métodos matemáticos a mano. Las pruebas pueden comparar arreglos con `numpy.testing`.
- Distingue el original, la entrada activa y el resultado. Solo una acción explícita puede promover el último resultado completo y vigente.
- Usa datos sintéticos en pruebas. Revisa [la política de seguridad](SECURITY.md) antes de añadir muestras o registros.
