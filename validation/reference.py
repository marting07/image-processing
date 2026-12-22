"""Repite las prácticas con Ondas RGB o, bajo petición, con la copia local de Lena."""

from argparse import ArgumentParser
from contextlib import contextmanager
import os
from time import monotonic

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.app.window import DEMO_PATH, MainWindow
from image_processing.operations.detail import pixel_detail
from image_processing.operations.neighborhood import filter_image
from validation.checks import require, wait


@contextmanager
def practice(name):
    start = monotonic()
    yield
    print(f"{name} · {monotonic() - start:.3f} s", flush=True)


def select(box, value):
    index = next((i for i in range(box.count()) if box.itemData(i) == value), -1)
    require(index >= 0, f"Opción desconocida {value}.")
    box.setCurrentIndex(index)


def inspect(window, lena):
    if lena:
        require(DEMO_PATH.is_file(), "Falta la copia local de Lena.")
        window.open_path(DEMO_PATH)
    else:
        window.generate("waves", 512, 512)
    wait(window.worker, "la carga")
    session = window.session
    require(session is not None and session.original.shape == (512, 512, 3),
            "Se necesita una referencia RGB de 512 × 512.")
    original = session.original.copy()
    for i, mode in enumerate(("r", "g", "b", "compare")):
        window.modes[mode].click()
        wait(window.worker, mode)
        require(session.mode == mode, f"Falló la vista {mode}.")
        expected = original if mode == "compare" else original[:, :, i]
        for color in (False, True):
            window.palettes[color].click()
            require(window.color == color and np.array_equal(session.view, expected),
                    f"Falló la separación o recomposición en {mode}.")
    window.modes["original"].click()
    window.experiment_button.click()
    return original


def apply(panel):
    require(panel.apply_button.isEnabled(), "Aplicar está deshabilitado.")
    panel.apply_button.click()
    wait(panel.worker, panel.state.operation)
    require(panel.state.can_promote, "Falta el resultado completo.")
    if panel.histogram_button.isChecked():
        require(panel.counts is not None, "Faltan histogramas.")
        for counts, image in zip(panel.counts, (panel.state.input, panel.state.result), strict=True):
            require(len(counts) == (3 if image.ndim == 3 else 1)
                    and all(sum(channel) == 512 * 512 for channel in counts),
                    "Los conteos por canal no cubren la imagen.")
    return panel.state.result


def chain(panel, original):
    rgb = tuple(map(int, original[256, 256]))
    panel.negative_button.click()
    require(tuple(apply(panel)[256, 256]) == tuple(255 - v for v in rgb),
            "Falló el negativo independiente.")
    panel.brightness_button.click()
    panel.delta.setValue(20)
    apply(panel)
    panel.promote_button.click()
    panel.negative_button.click()
    require(panel.state.steps == 1 and tuple(apply(panel)[256, 256])
            == tuple(255 - min(255, v + 20) for v in rgb), "Falló el encadenamiento.")
    panel.reset_button.click()
    require(panel.state.steps == 0 and np.array_equal(panel.state.input, original),
            "Falló la restauración.")


def intensity(panel, original):
    panel.histogram_button.click()
    panel.contrast_button.click()
    panel.delta.setValue(140)
    apply(panel)
    panel.buttons["gray"].click()
    gray = apply(panel)
    require(gray[256, 256] == (sum(map(int, original[256, 256])) + 1) // 3,
            "El gris debe partir de la entrada original.")
    panel.promote_button.click()
    panel.buttons["range"].click()
    apply(panel)
    levels = panel.counts[1][0]
    require(sum(levels[10:51]) == 512 * 512, "Rango fuera de 10–50.")
    panel.buttons["sigmoid"].click()
    for beta in (10, 100):
        panel.delta.setValue(beta)
        apply(panel)
    panel.threshold_button.click()
    panel.delta.setValue(128)
    apply(panel)
    levels = panel.counts[1][0]
    require(levels[0] + levels[255] == 512 * 512, "El umbral dejó valores intermedios.")
    panel.histogram_button.click()
    panel.reset_button.click()


def neighborhoods(panel, original):
    panel.neighborhood_button.click()
    select(panel.size_box, 9)
    for kind in ("mean", "binomial"):
        panel.buttons[kind].click()
        for border in ("replicate", "zero", "reflect"):
            select(panel.border_box, border)
            result = apply(panel)
            for x, y in ((0, 0), (256, 256), (511, 511)):
                expected = tuple(pixel_detail(original, x, y, kind, 9, border, i).result
                                 for i in range(3))
                require(tuple(result[y, x]) == expected, f"Falló {kind} con borde {border}.")


def geometry(panel, original):
    panel.geometry_button.click()
    controls = panel.geometry_controls
    for method in ("nearest", "bilinear"):
        select(controls.interpolation, method)
        select(controls.method, "identity")
        require(np.array_equal(apply(panel), original), f"Falló la identidad con {method}.")
        select(controls.method, "rotation")
        panel.delta.setValue(25)
        require(tuple(apply(panel)[0, 0]) == (0, 0, 0), "Falló el fondo del giro.")
        select(controls.method, "perspective")
        panel.delta.setValue(10)
        require(tuple(apply(panel)[0, 250]) == tuple(original[0, 200]),
                "Falló el punto de control proyectivo.")


def kernels(panel, original):
    panel.kernel_button.click()
    controls = panel.kernel_controls
    select(controls.border, "replicate")
    for name, kind in (("Media", "mean"), ("Binomial", "binomial")):
        controls.preset.setCurrentText(name)
        expected = filter_image(original, kind, 3, "replicate")
        for method in ("convolution", "correlation"):
            select(controls.method, method)
            require(np.array_equal(apply(panel), expected),
                    f"{name} difiere del cálculo separable con {method}.")
    controls.preset.setCurrentText("Relieve")
    for method, sign in (("convolution", -1), ("correlation", 1)):
        select(controls.method, method)
        result = apply(panel)
        for channel in range(3):
            # Suma de los tres vecinos positivos menos los tres negativos.
            plane = original[:, :, channel]
            positive = int(plane[256, 257]) + int(plane[257, 256]) + int(plane[257, 257])
            negative = int(plane[255, 255]) + int(plane[255, 256]) + int(plane[256, 255])
            expected = min(255, max(0, 128 + sign * (positive - negative)))
            require(result[256, 256, channel] == expected, f"Orientación incorrecta en {method}.")


def fourier(window, original):
    previous = window.experiment.state.result
    window.fourier_button.click()
    dialog = window.fourier
    try:
        wait(window.worker, "la FFT")
        result = dialog.analysis
        require(result is not None and result.plane.shape == (512, 512)
                and np.array_equal(result.plane, result.restored) and result.maximum < 1e-8,
                "La inversa de la FFT no recuperó el plano completo.")
        select(dialog.region, (64, 64))
        select(dialog.channel, "r")
        select(dialog.method, "compare")
        dialog.run.click()
        wait(window.worker, "la comparación de Fourier")
        sample = dialog.analysis
        require(sample is not None and sample.difference < 1e-7
                and np.array_equal(sample.restored, original[224:288, 224:288, 0]),
                "Diferencia inesperada en la región central de 64 × 64.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "El análisis cambió el experimento.")


def filtering(window):
    previous = window.experiment.state.result
    window.fourier_button.click()
    dialog = window.fourier
    try:
        wait(window.worker, "la FFT de la entrada")
        dialog.filter_button.click()
        panel = dialog.filter_dialog
        select(panel.size, 9)
        for band in (False, True):
            select(panel.band, band)
            panel.run.click()
            wait(window.worker, "el filtro binomial")
            result = panel.data
            require(result is not None and result.difference < 1e-8
                    and np.array_equal(result.output, result.spatial_view),
                    "No coinciden la convolución circular y el filtrado por Fourier.")
            if not band:
                low = result.inverse
        for y, row in enumerate(dialog.analysis.plane):
            for x, value in enumerate(row):
                total = complex(low[y, x]) + complex(result.inverse[y, x])
                require(abs(total - int(value)) < 1e-8, "Las dos bandas no recuperan la entrada.")
        select(panel.family, "ideal")
        panel.cutoff.setValue(0.06)
        panel.run.click()
        wait(window.worker, "el pasa altas ideal")
        require(panel.data is not None and panel.data.filtered[0, 0] == 0
                and panel.data.imaginary < 1e-8, "Falló el rechazo de la continua.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "El filtro alteró el resultado anterior.")


def registration(window):
    previous = window.experiment.state.result
    window.registration_button.click()
    dialog = window.registration
    try:
        wait(window.worker, "el registro afín")
        result = dialog.data
        require(result is not None and result.corner_error < 0.3,
                "La matriz estimada no recuperó las esquinas de la referencia.")
        c = result.comparison
        require(c.count > 0.9 * c.valid.size and c.final < c.initial / 4,
                "Revisa el soporte y la reducción del error de registro.")
        dialog.before.click()
        dialog.amplify.click()
        require(dialog.data is result, "Cambiar la vista alteró la estimación.")
        select(dialog.method, "gn")
        for field, value in ((dialog.tx, 4), (dialog.ty, -3), (dialog.angle, 0),
                             (dialog.sx, 100), (dialog.sy, 100)):
            field.setValue(value)
        dialog.run.click()
        wait(window.worker, "la traslación con Gauss–Newton")
        result = dialog.data
        require(result is not None and result.corner_error < 0.01
                and result.comparison.final < 0.01, "No se recuperó la traslación.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "El registro cambió el resultado previo.")


def stereo(window):
    previous = window.experiment.state.result
    window.stereo_button.click()
    dialog = window.stereo
    try:
        wait(window.worker, "la búsqueda estéreo")
        data = dialog.data
        require(data is not None and data.evaluated > 0.9 * data.visible and data.mae < 0.05,
                "La disparidad no recuperó la escena de dos planos.")
        require(data.matches.disparity[256, 256] == 12 and dialog.depth.meters[256, 256] == 3.5,
                "Falló la triangulación del primer plano.")
        dialog.baseline.setValue(120)
        wait(window.worker, "el cambio de base")
        require(dialog.data is data and dialog.depth.meters[256, 256] == 7,
                "Cambiar la base debe escalar Z y conservar la disparidad.")
        select(dialog.scene, "flat")
        dialog.metric.setCurrentIndex(dialog.metric.findText("SSD"))
        dialog.run.click()
        wait(window.worker, "el plano único")
        require(dialog.data is not None and dialog.data.mae == 0
                and dialog.data.evaluated > 0.9 * dialog.data.visible,
                "Revisa la traslación horizontal y la búsqueda SSD.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "Estéreo modificó el resultado previo.")


def flow(window):
    previous = window.experiment.state.result
    window.flow_button.click()
    dialog = window.flow
    try:
        wait(window.worker, "el flujo óptico")
        data = dialog.data
        require(data is not None and len(data.vectors) == 961
                and data.evaluated > 0.75 * len(data.vectors) and data.mean_error < 1,
                "Revisa la cobertura y el error del campo con giro.")
        dialog.truth.click()
        dialog.rejected.click()
        dialog.scale.setValue(3)
        require(dialog.data is data, "La visualización cambió los vectores.")
        dialog.tx.setValue(4)
        dialog.ty.setValue(-3)
        dialog.angle.setValue(0)
        dialog.run.click()
        wait(window.worker, "la traslación con Lucas–Kanade")
        data = dialog.data
        require(data is not None and data.evaluated > 0.85 * len(data.vectors)
                and data.mean_error < 0.1, "Falló la traslación local.")
        dialog.canvas.pixelSelected.emit(256, 256)
        p = dialog.selected
        require(p.status == "ok" and abs(p.u - 4) < 0.01 and abs(p.v + 3) < 0.01
                and p.history[-1].level == 0, "Revisa el vector central y sus iteraciones.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "Flujo modificó el resultado previo.")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lena", action="store_true", help="Exigir Lena local de 512 × 512.")
    options = parser.parse_args()
    app = QApplication([])
    window = MainWindow()
    errors = []
    window.worker.failed.connect(errors.append)
    window.show()
    try:
        with practice("1 · Carga, canales y recomposición"):
            original = inspect(window, options.lena)
        panel = window.experiment
        with practice("2 · Brillo, negativo y cadena"):
            chain(panel, original)
        with practice("3 · Intensidad e histogramas"):
            intensity(panel, original)
        with practice("4 · Vecindades y bordes"):
            neighborhoods(panel, original)
        with practice("5 · Geometría e interpolación"):
            geometry(panel, original)
        with practice("7 · Convolución y correlación"):
            kernels(panel, original)
        with practice("8 · FFT, DFT e inversa"):
            fourier(window, original)
        with practice("9 · Filtrado espacial y frecuencial"):
            filtering(window)
        with practice("10 · Registro paramétrico"):
            registration(window)
        with practice("11 · Estereoscopía y profundidad"):
            stereo(window)
        with practice("12 · Flujo óptico y Lucas–Kanade"):
            flow(window)
        require(not errors and np.array_equal(window.session.original, original),
                "Hubo errores o cambió el original.")
    finally:
        window.close()
        app.processEvents()


if __name__ == "__main__":
    main()
