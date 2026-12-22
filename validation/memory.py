"""Control opcional en macOS y Linux. Ejecutar con python -B -m validation.memory."""

import os
import sys
from multiprocessing import active_children
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QApplication

from image_processing.app.window import MainWindow
from validation.checks import require, wait


def peak_mib():
    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / (1024 ** 2 if sys.platform == "darwin" else 1024)


def save_png(path, width):
    frame = QImage(width, 4000, QImage.Format.Format_RGB888)
    frame.fill(QColor(10, 100, 250))
    require(frame.save(str(path), "PNG"), "No se pudo crear el PNG sintético.")


def check(image, rgb):
    require(image is not None and image.shape == (4000, 4000, 3),
            "Se esperaba una imagen RGB de 4000 × 4000.")
    for y, x in ((0, 0), (2000, 2000), (3999, 3999)):
        require(tuple(image[y, x]) == rgb, f"Muestra incorrecta en ({x}, {y}).")


def run(source, oversized):
    window = MainWindow()
    worker = window.worker
    errors = []
    worker.failed.connect(errors.append)
    window.show()
    try:
        start = monotonic()
        window.open_path(source)
        wait(worker, "la carga")
        session = window.session
        require(not errors and session is not None, "Falló la carga al límite.")
        check(session.original, (10, 100, 250))
        print(f"Carga RGB 4000 × 4000 con spawn: {monotonic() - start:.3f} s", flush=True)

        window.experiment_button.click()
        panel = window.experiment
        state = panel.state
        require(state is not None, "No se pudo abrir el experimento.")
        start = monotonic()
        panel.negative_button.click()
        panel.apply_button.click()
        wait(worker, "el negativo")
        require(not errors and state.can_promote, "Falló el negativo completo.")
        check(state.result, (245, 155, 5))
        print(f"Negativo completo: {monotonic() - start:.3f} s")
        panel.promote_button.click()
        require(state.steps == 1 and state.result is None, "Falló la promoción.")
        check(state.input, (245, 155, 5))

        window.open_path(oversized)
        wait(worker, "el rechazo")
        require(len(errors) == 1 and "16 megapíxeles" in errors[0],
                "Se esperaba un rechazo por exceso de píxeles.")
        require(window.session is session and panel.state is state and state.steps == 1,
                "La carga rechazada alteró la sesión.")
        check(state.input, (245, 155, 5))
        panel.reset_button.click()
        require(state.steps == 0 and state.input is state.original, "Falló la restauración.")
        check(state.input, (10, 100, 250))
        print("Promoción, rechazo de 4001 × 4000 y restauración correctos.")

        peaks = []
        worker.submit(peak_mib, (), peaks.append)
        wait(worker, "la medición")
        require(len(peaks) == 1, "No se pudo medir el proceso de cálculo.")
        children = active_children()
        require(len(children) == 1, "Se esperaba un único proceso de cálculo.")
    finally:
        start = monotonic()
        window.close()

    child = children[0]
    # El ejecutor recoge al hijo desde su propio hilo. Evitar un segundo join simultáneo.
    deadline = monotonic() + 10
    while child.exitcode is None and monotonic() < deadline:
        sleep(0.01)
    require(child.exitcode == 0 and worker.pool is None and not worker.timer.isActive(),
            f"Cierre incompleto. Código del hijo {child.exitcode}, temporizador {worker.timer.isActive()}.")
    print(f"Cierre hasta la salida del proceso: {monotonic() - start:.3f} s")
    print(f"Pico RSS principal: {peak_mib():.1f} MiB · cálculo: {peaks[0]:.1f} MiB")


def main():
    require(sys.platform in ("darwin", "linux"), "Este control requiere macOS o Linux.")
    app = QApplication([])
    with TemporaryDirectory() as directory:
        source = Path(directory) / "limite.png"
        oversized = Path(directory) / "exceso.png"
        save_png(source, 4000)
        save_png(oversized, 4001)
        run(source, oversized)
    app.processEvents()


if __name__ == "__main__":
    main()
