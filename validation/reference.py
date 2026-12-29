"""Repite las prácticas con Ondas RGB o, bajo petición, con la copia local de Lena."""

from argparse import ArgumentParser
from contextlib import contextmanager
from io import BytesIO
from math import isfinite, pi
import os
from time import monotonic

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.ppm import read_p3
from image_processing.app.representation import RepresentationDialog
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
    return original


def representation(window, original):
    dialog = RepresentationDialog(window.session.original, 256, 256, window)
    dialog.show()
    try:
        patch = original[255:257, 255:258]
        data = read_p3(BytesIO(dialog.text.encode("ascii")), max_pixels=6)
        require(np.array_equal(data, patch), "La muestra P3 difiere del original.")
        dialog.channels[0].setValue(255 - int(patch[1, 1, 0]))
        require(dialog.reset.isEnabled() and np.array_equal(window.session.original, original),
                "Editar la muestra alteró el original.")
        dialog.reset.click()
        require(np.array_equal(dialog.pixels, patch), "No se restauraron las seis tripletas.")
        dialog.example_button.click()
        dialog.cells[0].click()
        require("#FF0000" in dialog.gray.text() and "85" in dialog.gray.text(),
                "Revisa el gris del rojo en la matriz de colores.")
    finally:
        dialog.reject()
        dialog.deleteLater()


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


def geometry_study(panel, original):
    previous = panel.state.result
    panel.geometry_controls.explore.click()
    dialog = panel.mapping_dialog
    dialog.scene.setCurrentIndex(1)
    dialog.run.click()
    wait(panel.worker, "mapeo directo")
    data = dialog.data
    require(data is not None and data.interior == data.direct.holes == data.direct.outside == 12
            and data.direct.collisions == 0 and data.backward[0, 2] == 2,
            "Falló el ejemplo de escala de 4 × 6.")
    select(dialog.mode, "polar")
    wait(panel.worker, "reconstrucción log-polar")
    data = dialog.data
    require(data is not None and data.polar.shape == data.restored.shape == original.shape
            and 0 < data.mae < 40, "Falló la reconstrucción log-polar.")
    dialog.reconstruction.click()
    require(dialog.output.currentIndex() == 1, "La salida polar no coincide con la vista.")
    select(dialog.mode, "points")
    wait(panel.worker, "homografía")
    data = dialog.data
    require(data is not None and data.fit.rmse < 1e-7 and data.check_rmse < 1e-7,
            "Falló la reproyección en ajuste o reserva.")
    dialog.reject()
    require(panel.state.result is previous, "Cerrar la práctica cambió el resultado anterior.")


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


def signals(window, original):
    previous = window.experiment.state.result
    window.signals_button.click()
    dialog = window.signals
    try:
        dialog.profile.canvas.pixelSelected.emit(256, 256)
        select(dialog.profile.channel, "r")
        select(dialog.profile.span, 33)
        x = tuple(int(value) for value in original[256, 240:273, 0])
        require(dialog.data.source.series == (x,) and dialog.data.result.series[0][16] == x[16] - x[15],
                "La diferencia no corresponde al perfil rojo.")
        select(dialog.profile.method, "parity")
        even, odd = dialog.data.result.series
        require(odd[16] == 0 and all(a + b == v for a, b, v in zip(even, odd, x, strict=True)),
                "La suma de partes par e impar no recuperó el perfil.")
        select(dialog.mode, "wave")
        select(dialog.wave.kind, "period")
        for ms, period in ((100, 100), (200, 50), (300, 100)):
            select(dialog.wave.interval, ms)
            values = dialog.data.result.series[0]
            require(len(values) == 2 * period + 1 and
                    all(abs(values[i] - values[i + period]) < 1e-12 for i in range(period)),
                    "Falló el periodo discreto del coseno.")
        select(dialog.mode, "system")
        select(dialog.system.case, "advance")
        a, b = dialog.data.result.series
        require(a[6] == 4 and b[6] == 7, "Falta el contraejemplo de causalidad.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "Señales alteró el resultado previo.")


def sequence_sums(window, original):
    previous = window.experiment.state.result
    window.signals_button.click()
    signals_dialog = window.signals
    signals_dialog.profile.canvas.pixelSelected.emit(256, 256)
    select(signals_dialog.profile.channel, "r")
    signals_dialog.explore.click()
    dialog = signals_dialog.sequence
    try:
        row = tuple(int(value) for value in original[256, 240:273, 0])
        require(dialog.data.source.series == (row,), "La ventana 7C no corresponde al perfil rojo.")
        for method, direction in (("convolution", -1), ("correlation", 1)):
            select(dialog.method, method)
            expected = sum((k + 1) * row[16 + direction * k] for k in range(3))
            series = dialog.data.result
            require(series.series[0][series.axis.index(16)] == expected,
                    "La orientación del núcleo 1D es incorrecta.")
        select(dialog.support, "periodic")
        require(dialog.data.result.series[0][-1] == row[-1] + 2*row[0] + 3*row[1],
                "La correlación no envuelve el extremo derecho.")
        select(dialog.scene, "ramp")
        require(dialog.data.peaks == (0, 5, 10, 15, 20), "Faltan máximos empatados.")
        select(dialog.scene, "tone")
        real, imag = dialog.data.result.series
        require(abs(real[0] - 0.5) < 1e-12 and abs(imag[0] + 0.5) < 1e-12,
                "La media de dos muestras no conserva el desfase previsto.")
    finally:
        dialog.reject()
        signals_dialog.reject()
    require(window.experiment.state.result is previous, "Las sumas 1D cambiaron el resultado previo.")


def spatial_derivatives(window, original):
    previous = window.experiment.state.result
    window.spatial_button.click()
    d = window.spatial
    try:
        wait(window.worker, "derivadas de gaussiana")
        require(d.data is not None, "Faltan los mapas de derivadas.")
        gray = (sum(int(v) for v in original[256, 256]) + 1) // 3
        require(d.data["input"][256, 256] == gray, "El perfil gris cambió de origen.")
        select(d.pair, "mixed")
        fields = d.data
        require(fields["laplacian"][256, 256] == fields["dxx"][256, 256] + fields["dyy"][256, 256],
                "La traza del Hessiano no coincide.")
        select(d.scene, "ramp")
        d.run.click()
        wait(window.worker, "rampa")
        for key, expected in (("dx", 2), ("dy", 1), ("magnitude", 5**0.5),
                              ("angle", 26.565051177078), ("laplacian", 0)):
            require(abs(d.data[key][32, 32] - expected) < 1e-9, f"Rampa incorrecta en {key}.")
        select(d.scene, "step")
        select(d.method, "central")
        d.run.click()
        wait(window.worker, "escalón")
        require(d.data["dx"][32, 32] == 80 and d.data["laplacian"][32, 32] == -160,
                "Las diferencias del escalón perdieron el signo.")
        require(not d.promote.isEnabled(), "Una escena de control admite promoción.")
    finally:
        d.reject()
    require(window.experiment.state.result is previous, "Derivadas alteró el resultado previo.")


def integral_regions(window, original):
    previous = window.experiment.state.result
    window.integral_button.click()
    d = window.integral
    try:
        wait(window.worker, "imagen integral")
        require(d.data is not None, "Falta la tabla de prefijos.")
        table = d.data.table
        for x, y in ((0, 0), (511, 511), (256, 256)):
            d.frames[0].pixelSelected.emit(x, y)
            require(d.result.direct == d.result.total == d.data.sums[y, x],
                    "La suma integral no coincide con la caja directa.")
        select(d.mode, "free")
        d.frames[0].pixelSelected.emit(320, 330)
        d.frames[1].pixelSelected.emit(202, 229)
        expected = 0
        for y in range(229, 331):
            for x in range(202, 321):
                expected += (sum(int(v) for v in original[y, x]) + 1) // 3
        require(d.result.area == 12138 and d.result.total == expected and d.data.table is table,
                "El rectángulo libre cambió de límites o de tabla.")
        select(d.scene, "example")
        d.run.click()
        wait(window.worker, "ejemplo 4.7.1")
        require(d.result.terms == (20, 5, 8, 2) and d.result.total == 9,
                "El ejemplo no reproduce los cuatro prefijos.")
        for y in range(5):
            for x in range(7):
                count = (2 if x in (0, 6) else 3) * (2 if y in (0, 4) else 3)
                require(d.data.table[y+1, x+1] == (x+1)*(y+1) and d.data.sums[y, x] == count,
                        "La matriz del ejemplo 4.7.1 no coincide.")
        require(not d.promote.isEnabled(), "El ejemplo admite promoción.")
    finally:
        d.reject()
    require(window.experiment.state.result is previous, "Integral alteró el resultado previo.")


def fourier_examples(dialog):
    result = dialog.analysis
    dialog.explore.click()
    d = dialog.study
    try:
        row = tuple(int(v) for v in result.plane[256, 248:264])
        require(d.data.source == row and d.data.error < 1e-9, "Falló la síntesis del perfil.")
        d.count.setValue(1)
        require(all(abs(v - sum(row)/16) < 1e-9 for v in d.data.left), "Falló la continua.")
        select(d.case, "four")
        require(abs(d.data.spectrum[1] + 3j) < 1e-9, "Signo incorrecto en 5.2.2.")
        select(d.case, "pulse")
        require(d.data.error < 1e-9 and len(d.data.left) == 9, "Falló la síntesis del pulso.")
        select(d.group, "fft")
        require(d.stage.value() == 3 and d.data.error < 1e-9, "Fallaron las mariposas.")
        select(d.group, "pairs")
        select(d.case, "leakage")
        require(d.data.error < 1e-9 and abs(d.data.left[6]) > 80, "Fuga espectral incorrecta.")
        select(d.group, "identities")
        select(d.case, "5.5.13")
        require(d.data.left == (sum(v*v for v in row),) and d.data.error < 1e-8,
                "Falló Parseval sobre el perfil.")
        select(d.group, "planes")
        wait(d.worker, "el recorte de Fourier")
        require(np.array_equal(d.data.source, result.plane[248:264, 248:264])
                and d.data.error < 1e-8, "Falló el recorte central.")
        select(d.case, "matrix")
        wait(d.worker, "el ejemplo 5.6.1")
        require(abs(d.data.result[1, 1] - (-4+4j)) < 1e-9, "Falló la segunda pasada.")
        select(d.group, "convolution")
        for mode, size in (("circular", 16), ("linear", 18)):
            select(d.support, mode)
            wait(d.worker, "la convolución " + mode)
            require(d.data.result.shape == (size, size) and d.data.error < 1e-8,
                    "Falló la convolución " + mode)
    finally:
        d.reject()
    require(dialog.analysis is result, "8B reemplazó el análisis de entrada.")


def sampling_examples(dialog):
    analysis = dialog.analysis
    dialog.sampling.click()
    d = dialog.study
    try:
        wait(d.worker, "el diezmado por dos")
        require(d.data is not None and np.array_equal(d.data.values.raw, analysis.plane[::2, ::2]),
                "El diezmado no conservó la rejilla original.")
        select(d.size, 128)
        select(d.factor, 4)
        d.offset.setValue(3)
        wait(d.worker, "el recorte desplazado")
        require(d.data is not None and d.data.values.rms > 0
                and np.array_equal(d.data.values.raw, analysis.plane[195:320:4, 195:320:4]),
                "Falló el desfase de la rejilla.")
        select(d.topic, "profile")
        require(d.data.second.axis[-1] == 16, "Falló el límite del espectro diezmado.")
        select(d.topic, "rebuild")
        row = d.data.first.series
        require(row[0] == tuple(analysis.plane[256, 192:320]) and row[0][3::4] == row[1][3::4],
                "La sinc alteró las muestras retenidas.")
        select(d.topic, "nyquist")
        select(d.step, 10)
        select(d.phase, pi/2)
        require(max(d.data.second.series[0]) < 1e-9, "Falló el caso límite de Nyquist.")
        select(d.topic, "comb")
        require(abs(d.data.second.series[0][25] - 25) < 1e-9, "Falló el peine discreto.")
        select(d.topic, "lines")
        require(d.data.second.axis == (-24, -12, 0, 12, 24), "Falló el peine continuo.")
        select(d.topic, "copies")
        require(d.data.second.series[0][168] == 0.5, "Falló el solapamiento a 6 Hz.")
        select(d.topic, "sinc")
        select(d.truncation, "book")
        require(abs(d.data.first.series[1][24] - 0.928864338) < 1e-9,
                "No coincide la interpolación del ejemplo 3.")
    finally:
        d.reject()
    require(dialog.analysis is analysis, "Muestreo reemplazó el análisis de Fourier.")


def cosine_examples(dialog):
    analysis = dialog.analysis
    dialog.cosine.click()
    d = dialog.study
    try:
        wait(d.worker, "la DCT global y por bloques")
        require(d.data is not None and [v.result.count for v in d.data] == [24576, 24576],
                "El 10 % debe conservar seis coeficientes por bloque en la comparación.")
        cache = d.prepared
        for mode in ("mask", "error", "image"):
            select(d.mode, mode)
            d.images[1].pixelSelected.emit(127, 63)
            require((d.x, d.y) == (127, 63), "Selección incorrecta en el segundo panel.")
        select(d.topic, "figure")
        wait(d.worker, "la figura 6.17")
        require(d.data is not None and d.data[0].result.count == 26214,
                "El redondeo global de la figura 6.17 cambió.")
        select(d.topic, "compare")
        d.percent.setValue(100)
        wait(d.worker, "la reconstrucción del plano completo")
        require(d.prepared is cache and d.data is not None and len(d.data) == 2
                and all(np.array_equal(view.image, analysis.plane)
                        and view.result.maximum < 1e-9 for view in d.data),
                "La DCT al 100 % debe recuperar el plano de entrada.")
        select(d.topic, "profile")
        for kind in range(1, 5):
            select(d.examples.kind, kind)
            a, b = d.examples.graphs[0].series
            require(max(abs(x-y) for x, y in zip(a, b)) < 1e-9,
                    "La DCT del perfil perdió muestras.")
        select(d.topic, "odd")
        require(d.examples.graphs[1].series[0][0] == 19, "Continua incorrecta en 6.1.2.")
        select(d.topic, "noise")
        require(not any(d.examples.graphs[1].series[1][16:]), "Corte incorrecto en 6.2.3.")
        select(d.topic, "passes")
        select(d.examples.order, False)
    finally:
        d.reject()
    require(dialog.analysis is analysis, "Coseno reemplazó el análisis de Fourier.")


def wavelet_examples(dialog):
    analysis = dialog.analysis
    dialog.wavelets.click()
    d = dialog.study
    try:
        for depth in (1, 2, 3):
            d.levels.setValue(depth)
            wait(d.worker, "la figura 6.20")
            require(d.data is not None, "Faltan las subbandas de Haar.")
            view = d.data.views[0]
            require(view.result.count == 512**2 // 4**depth, "Máscara LL incorrecta.")
            side = 2**depth
            patch = analysis.plane[:side, :side]
            mean = sum(int(v) for v in patch.flat) / patch.size
            require(abs(view.result.restored[0, 0] - mean) < 1e-9,
                    "La aproximación debe recuperar la media de cada bloque.")
            select(d.keep, "all")
            wait(d.worker, "la síntesis de todas las bandas")
            require(d.data is not None and d.data.views[0].result.maximum < 1e-9
                    and np.array_equal(d.data.views[0].image, analysis.plane),
                    "La síntesis de Haar perdió píxeles.")
            select(d.keep, "LL")
        select(d.topic, "compare")
        wait(d.worker, "la comparación Haar y DCT")
        require(d.data is not None and [v.result.count for v in d.data.views] == [4096]*3,
                "No coincide el número de posiciones.")
        haar, _, blocks = d.data.views
        require(np.array_equal(haar.image, blocks.image),
                "La media de 8 × 8 difiere de la continua de cada bloque.")
        select(d.topic, "signal")
        d.signal.threshold.setValue(9)
        require(d.signal.graph.series[1] == (51, 51, 19, 19, 45, 45, 37, 13),
                "Salida inesperada en el ejemplo de ocho muestras.")
    finally:
        d.reject()
    require(dialog.analysis is analysis, "Wavelets reemplazó el análisis de Fourier.")


def band_examples(dialog):
    analysis = dialog.analysis
    dialog.bands.click()
    d = dialog.study
    try:
        wait(d.worker, "el paso y rechazo de banda")
        require(d.data is not None and abs(d.data.gain[0, 64] - 1) < 1e-12
                and d.data.gain[0, 64] == d.data.gain[0, -64],
                "El par gaussiano no está sintonizado a ±64.")
        d.angle.setValue(90)
        wait(d.worker, "el cambio de dirección")
        require(d.data is not None and abs(d.data.gain[64, 0] - 1) < 1e-12
                and d.data.gain[0, 64] < 1e-8, "La banda no giró con la normal.")
        select(d.topic, "gabor")
        wait(d.worker, "Gabor en el plano")
        require(d.data is not None and d.data.gain is None and d.data.rms > 0,
                "Falta la respuesta compleja de Gabor.")
        select(d.topic, "signals")
        panel = d.signals
        select(panel.case, "gaussian")
        require(abs(panel.source.target - 16/pi) < 1e-12, "Se perdió el centro fraccionario.")
        select(panel.case, "tuning")
        for rate, k in ((800, 16), (1600, 8)):
            select(panel.rate, rate)
            require(panel.center.value() == k, "No coincide el índice de 100 Hz.")
    finally:
        d.reject()
    require(dialog.analysis is analysis, "Bandas reemplazó el análisis de Fourier.")


def restoration_example(dialog):
    analysis = dialog.analysis
    dialog.wiener.click()
    d = dialog.study
    try:
        wait(d.worker, "la restauración laplaciana")
        ex = d.experiment
        require(d.data is not None and np.array_equal(ex.original, analysis.plane)
                and ex.baseline.rmse > 0 and isfinite(d.data.evaluation.psnr)
                and d.data.blocked == 0, "Falta la restauración de la observación inicial.")
        initial = d.data.evaluation.rmse
        select(d.mode, "gain")
        require("(0, 0)" in d.readout.text() and d.data.gain[0, 0] == 1,
                "El laplaciano debería conservar la componente continua.")
        d.strength.setValue(0)
        wait(d.worker, "la inversa protegida")
        require(d.data is not None and d.data.blocked > 0 and d.experiment is ex
                and d.data.evaluation.rmse > initial, "Revisar la inversión sin regularizar.")
        select(d.operator, "constant")
        d.strength.setValue(.01)
        wait(d.worker, "la penalización constante")
        select(d.mode, "error")
        require(d.data is not None and d.experiment is ex and d.data.blocked == 0
                and abs(d.data.gain[0, 0] - 1/1.01) < 1e-12 and not d.promote.isEnabled(),
                "Cambió la observación o la regularización constante.")
    finally:
        d.reject()
    require(dialog.analysis is analysis, "Wiener reemplazó el análisis de Fourier.")


def membrane_example(dialog):
    analysis = dialog.analysis
    dialog.membrane.click()
    d = dialog.study
    try:
        wait(d.worker, "la membrana de peso 1")
        require(d.data is not None, "Falta la solución periódica.")
        r = d.data.solution
        require(r.final.total < r.initial.total and r.max_residual < 1e-8
                and r.gain[0, 0] == 1 and abs(r.gain[256, 256] - 1/9) < 1e-12,
                "Revisar la energía, el residuo o la respuesta de la membrana.")
        select(d.mode, "signal")
        require(abs(d.signal.data.free[0] - 13/21) < 1e-12
                and abs(d.signal.data.periodic[0] - 7/15) < 1e-12,
                "Las condiciones de frontera de la señal no coinciden.")
        d.weight.setValue(1000)
        require(abs(d.signal.gains[2][0] - 1/4001) < 1e-12, "Revisar la figura 7.30.")
        select(d.mode, "probability")
        panel = d.probability
        require(panel.result.a_given_b == .4 and abs(panel.post[0] - .5) < 1e-12
                and panel.estimate == (3, 2.25), "Revisar la tabla de Bayes o ML y MAP.")
        select(d.mode, "image")
        wait(d.worker, "la membrana de peso 1000")
        require(d.data is not None and d.data.solution.max_residual < 1e-7
                and d.data.solution.final.roughness < r.final.roughness
                and d.data.solution.final.fidelity > r.final.fidelity,
                "El peso debe aumentar el suavizado y el cambio respecto de la entrada.")
    finally:
        d.reject()
    require(dialog.analysis is analysis, "La membrana reemplazó el análisis de Fourier.")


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
        with practice("8B · Experimentos de Fourier"):
            fourier_examples(dialog)
        with practice("8C · Muestreo y aliasing"):
            sampling_examples(dialog)
        with practice("8D · Coseno y compresión"):
            cosine_examples(dialog)
        with practice("8E · Wavelets y comparación con DCT"):
            wavelet_examples(dialog)
        with practice("9B · Bandas y orientación"):
            band_examples(dialog)
        with practice("9C · Restauración con Wiener"):
            restoration_example(dialog)
        with practice("9E · Membrana, señal y probabilidad"):
            membrane_example(dialog)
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


def local_filters(window):
    previous = window.experiment.state.result
    window.filters_button.click()
    dialog = window.filters
    try:
        wait(window.worker, "la comparación con ruido impulsivo")
        r = dialog.data
        require(r is not None and (r.salt, r.pepper) == (1291, 1234)
                and r.median_rmse < r.mean_rmse < r.noisy_rmse,
                "Revisar el experimento de la figura 7.26.")
        dialog.frames[1].pixelSelected.emit(0, 0)
        require("4 valores" in dialog.detail.text(), "La esquina debe usar cuatro muestras.")
        select(dialog.mode, "binary")
        wait(window.worker, "la dilatación binaria")
        dilated = dialog.data
        require(dilated is not None and dilated.after > dilated.before
                and dilated.changed == dilated.after - dilated.before,
                "La dilatación no conservó la máscara inicial.")
        select(dialog.operation, "closing")
        wait(window.worker, "el cierre")
        require(dialog.data is not None and np.array_equal(dialog.data.intermediate, dilated.result)
                and not dialog.data.result[0, 0], "El cierre debe erosionar la dilatación.")
        select(dialog.operation, "edge")
        wait(window.worker, "el borde exterior")
        require(dialog.data is not None and np.array_equal(dialog.data.result, dilated.changes),
                "El borde debe contener solo las adiciones de la dilatación.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "Los filtros alteraron el resultado previo.")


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


def camera(window):
    previous = window.experiment.state.result
    window.camera_button.click()
    dialog = window.camera
    try:
        model = dialog.data
        require(model is not None and abs(model.depth - 3500) < 1e-9
                and abs(model.disparity - 12) < 1e-9,
                "Revisa la proyección y la relación entre focal, base y profundidad.")
        dialog.distance.setValue(7000)
        require(abs(dialog.data.disparity - 6) < 1e-9, "Doblar Z debe reducir a la mitad d.")
        select(dialog.mode, "fit")
        require(dialog.data is not None and 0 < dialog.data.reserve_rmse < 2,
                "La calibración del cubo no predice los puntos reservados.")
        select(dialog.scene, "notes")
        dialog.noise.setValue(0)
        data = dialog.data
        require(data is not None and data.reserve_rmse < 1e-5
                and abs(data.factors.center[0] - 1000.0007) < 1e-3 and data.fit.behind == 6,
                "El ejemplo 9.4.5 no coincide con los apuntes.")
        select(dialog.scene, "flat")
        require(dialog.data is None and "coplanares" in dialog.status.text(),
                "Una escena plana debe rechazarse.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "La cámara cambió el resultado previo.")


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
        dialog.count.setValue(3)
        dialog.run.click()
        wait(window.worker, "la secuencia simulada")
        dialog.next.click()
        require(len(dialog.results) == 2 and dialog.data is dialog.results[1]
                and all(field.mean_error < 0.1 for field in dialog.results),
                "Revisa el campo de cada par de la secuencia.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "Flujo modificó el resultado previo.")


def segmentation(window):
    previous = window.experiment.state.result
    window.segmentation_button.click()
    dialog = window.segmentation
    try:
        wait(window.worker, "la segmentación de la entrada")
        data = dialog.data
        require(data is not None and data.level == data.otsu.level
                and sum(r.area for r in data.components.regions) == np.count_nonzero(data.mask),
                "Las áreas deben sumar los píxeles blancos.")
        select(dialog.scene, "shapes")
        wait(window.worker, "las figuras con ruido")
        data = dialog.data
        require(data is not None and data.level == 118 and len(data.components.regions) == 4
                and data.score.iou > 0.97, "Revisa el umbral y el área mínima.")
        dialog.noise.setValue(0)
        select(dialog.connectivity, 4)
        wait(window.worker, "las figuras sin ruido")
        data = dialog.data
        require(data is not None and data.score.iou == 1 and len(data.components.regions) == 5,
                "Con cuatro vecinos los cuadrados deben separarse.")
        dialog.slope.setValue(100)
        wait(window.worker, "la iluminación desigual")
        require(dialog.data is not None and dialog.data.score.iou < 0.5,
                "Un umbral único no debe resolver la iluminación desigual.")
        dialog.seeds.click()
        growing = dialog.study
        wait(window.worker, "el crecimiento con luz desigual")
        require(growing.data is not None and growing.data.score.iou == 1,
                "La media de cada región debe seguir la iluminación.")
        growing.reject()
        dialog.noise.setValue(10)
        wait(window.worker, "la luz desigual con ruido")
        dialog.seeds.click()
        growing = dialog.study
        select(growing.criterion, "neighbor")
        for tolerance, holds in ((25, True), (30, False)):
            growing.tolerance.setValue(tolerance)
            wait(window.worker, f"la tolerancia {tolerance}")
            iou = growing.data.score.iou if growing.data is not None else None
            require(iou is not None and (iou > 0.99 if holds else iou < 0.3),
                    "Revisa el derrame al comparar con el píxel vecino.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "Segmentar modificó el resultado previo.")


def corners(window):
    previous = window.experiment.state.result
    window.corners_action.trigger()
    dialog = window.corners
    try:
        wait(window.worker, "el tensor de la entrada")
        require(dialog.data is not None and sum(dialog.data.counts) == 512 * 512,
                "Cada píxel debe ser plano, borde o esquina.")
        select(dialog.scene, "figures")
        wait(window.worker, "las esquinas conocidas")
        for method in ("harris", "minimum"):
            select(dialog.method, method)
            wait(window.worker, f"la respuesta {method}")
            match = dialog.data.match if dialog.data is not None else None
            require(match is not None and len(match.found) == 14 and not match.extra,
                    "Se esperan las catorce esquinas y ningún punto en el disco.")
        dialog.noise.setValue(20)
        wait(window.worker, "el ruido alto")
        require(dialog.data is not None and len(dialog.data.match.extra) > 0,
                "Con ruido alto deben aparecer puntos sobrantes.")
        dialog.derivative.setValue(1.5)
        wait(window.worker, "la derivada más ancha")
        match = dialog.data.match if dialog.data is not None else None
        require(match is not None and len(match.found) == 14 and not match.extra,
                "Una derivada más ancha debe retirar los puntos del ruido.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "Puntos modificó el resultado previo.")


def edges(window):
    previous = window.experiment.state.result
    window.corners_action.trigger()
    parent = window.corners
    try:
        wait(window.worker, "el tensor de la entrada")
        select(parent.scene, "figures")
        wait(window.worker, "las esquinas conocidas")
        parent.edges.click()
        dialog = parent.study
        wait(window.worker, "los bordes con ruido moderado")
        score = dialog.data.score if dialog.data is not None else None
        require(score is not None and score.coverage == 1 and score.extra == 0
                and dialog.data.edges.pieces == 4, "Se esperan los cuatro contornos completos.")
        dialog.noise.setValue(20)
        dialog.sigma.setValue(1.5)
        dialog.high.setValue(20)
        for ratio, holds in ((100, False), (40, True)):
            dialog.ratio.setValue(ratio)
            wait(window.worker, f"la razón {ratio} %")
            score = dialog.data.score if dialog.data is not None else None
            require(score is not None and score.extra == 0
                    and (score.coverage > 0.99 if holds else score.coverage < 0.8),
                    "La histéresis debe cerrar los huecos sin añadir ruido.")
    finally:
        parent.reject()
    require(window.experiment.state.result is previous, "Bordes modificó el resultado previo.")


def lines(window):
    previous = window.experiment.state.result
    window.corners_action.trigger()
    parent = window.corners
    try:
        wait(window.worker, "el tensor de la entrada")
        select(parent.scene, "figures")
        wait(window.worker, "las esquinas conocidas")
        parent.edges.click()
        wait(window.worker, "los bordes conocidos")
        parent.study.lines.click()
        dialog = parent.study.study
        wait(window.worker, "las rectas con ruido moderado")
        dialog.noise.setValue(0)
        wait(window.worker, "las rectas sin ruido")
        match = dialog.data.match if dialog.data is not None else None
        require(match is not None and len(match.found) == 14 and not match.extra,
                "Se esperan los catorce lados sin sobrantes.")
        require(match.turn < 0.1 and match.offset < 0.4, "Los lados se desviaron.")
        select(dialog.voting, False)
        select(dialog.method, "window")
        wait(window.worker, "la votación en todos los ángulos")
        match = dialog.data.match if dialog.data is not None else None
        require(match is not None and len(match.extra) > 20,
                "Sin el gradiente deben aparecer rectas sobrantes.")
    finally:
        parent.reject()
    require(window.experiment.state.result is previous, "Rectas modificó el resultado previo.")


def circles(window):
    previous = window.experiment.state.result
    window.corners_action.trigger()
    parent = window.corners
    try:
        wait(window.worker, "el tensor de la entrada")
        select(parent.scene, "figures")
        wait(window.worker, "las esquinas conocidas")
        parent.edges.click()
        wait(window.worker, "los bordes conocidos")
        parent.study.circles.click()
        dialog = parent.study.study
        wait(window.worker, "las circunferencias con ruido moderado")
        match = dialog.data.match if dialog.data is not None else None
        require(match is not None and len(match.found) == 7 and not match.extra,
                "Se esperan las siete circunferencias sin sobrantes.")
        require(match.center < 0.1 and match.radius < 0.1, "Los centros o radios se desviaron.")
        select(dialog.mode, "fixed")
        for radius, count in ((30, 1), (33, 0)):
            dialog.first.setValue(radius)
            wait(window.worker, f"el radio fijo {radius}")
            require(dialog.data is not None and len(dialog.data.circles) == count,
                    "El radio fijo solo debe hallar la circunferencia de su tamaño.")
    finally:
        parent.reject()
    require(window.experiment.state.result is previous, "Círculos modificó el resultado previo.")


def regularization(window):
    previous = window.experiment.state.result
    window.regularization_action.trigger()
    dialog = window.regularization
    try:
        wait(window.worker, "la membrana de la entrada")
        select(dialog.scene, "figures")
        wait(window.worker, "la membrana de la escena")
        data = dialog.data
        require(data is not None, "No se obtuvo la solución.")
        seidel, conjugate, fourier = (data.estimates[name]
                                      for name in ("seidel", "conjugate", "fourier"))
        require(seidel.converged and conjugate.converged
                and len(conjugate.history) < len(seidel.history),
                "Ambos métodos deben converger y el gradiente conjugado, antes.")
        require(max(seidel.gap, conjugate.gap) < 0.02 and fourier.history[-1] < 1e-10,
                "Los tres métodos deben dar la misma solución.")
        require(fourier.rmse < data.noisy / 2, "La membrana debe reducir el ruido.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous,
            "Regularización modificó el resultado previo.")


def incomplete(window):
    previous = window.experiment.state.result
    window.regularization_action.trigger()
    parent = window.regularization
    try:
        wait(window.worker, "la membrana de la entrada")
        parent.incomplete.click()
        dialog = parent.study
        wait(window.worker, "la reconstrucción de la entrada")
        dialog.noise.setValue(10)
        select(dialog.scene, "figures")
        wait(window.worker, "la reconstrucción con pérdida al azar")
        data = dialog.data
        require(data is not None and data.estimates["conjugate"].converged
                and data.estimates["conjugate"].rmse_lost < data.mean_error / 4,
                "La membrana debe recuperar los píxeles perdidos al azar.")
        select(dialog.kind, "blocks")
        dialog.fraction.setValue(25)
        wait(window.worker, "la reconstrucción de los bloques")
        data = dialog.data
        require(data is not None and data.estimates["conjugate"].converged,
                "El gradiente conjugado debe completar los bloques.")
        require(2 * len(data.estimates["conjugate"].history) < len(data.estimates["seidel"].history),
                "Los bloques deben retrasar más a Gauss–Seidel.")
    finally:
        parent.reject()
    require(window.experiment.state.result is previous,
            "Datos incompletos modificó el resultado previo.")


def edge_preserving(window):
    previous = window.experiment.state.result
    window.regularization_action.trigger()
    parent = window.regularization
    try:
        wait(window.worker, "la membrana de la entrada")
        parent.preserving.click()
        dialog = parent.study
        wait(window.worker, "los bordes de la entrada")
        select(dialog.scene, "figures")
        wait(window.worker, "los bordes de la escena")
        data = dialog.data
        require(data is not None and data.result.converged, "El modelo convexo debe converger.")
        totals = [energy.total for energy in data.result.energies]
        require(all(after <= before for before, after in zip(totals, totals[1:])),
                "La energía no debe aumentar.")
        require(data.errors.edge < 0.6 * dialog.field.membrane_errors.edge
                and data.errors.flat < dialog.field.membrane_errors.flat,
                "Deben mejorar los contornos y las zonas planas.")
    finally:
        parent.reject()
    require(window.experiment.state.result is previous,
            "Bordes conservados modificó el resultado previo.")


def horn(window):
    previous = window.experiment.state.result
    window.horn_action.trigger()
    dialog = window.horn
    try:
        wait(window.worker, "el flujo denso de la entrada")
        select(dialog.scene, "figures")
        wait(window.worker, "el flujo denso de la escena")
        data = dialog.data
        require(data is not None and data.converged, "El gradiente conjugado debe converger.")
        require(data.errors.total < 0.15 * data.errors.still,
                "El campo debe acercarse al movimiento conocido.")
        dialog.multiscale.click()
        study = dialog.study
        wait(window.worker, "el flujo multiescala de la escena")
        data = study.data
        require(data is not None and data.progress[-1] < 0.06 * data.still,
                "La pirámide debe recuperar el desplazamiento grande.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "El flujo modificó el resultado previo.")


def parametric(window):
    previous = window.experiment.state.result
    window.parametric_action.trigger()
    dialog = window.parametric
    try:
        wait(window.worker, "los modelos de registro de la entrada")
        select(dialog.scene, "figures")
        wait(window.worker, "los modelos de registro de la escena")
        data = dialog.data
        require(data is not None and data.estimates["projective"].mean < 0.05,
                "La homografía debe acertar en los puntos de control.")
        require(data.estimates["affine"].mean > 2, "El modelo afín no explica la perspectiva.")
        select(dialog.scene, "texture")
        wait(window.worker, "los modelos de registro de la textura")
        dialog.tx.setValue(40)
        wait(window.worker, "el movimiento grande")
        select(dialog.start, "points")
        wait(window.worker, "el inicio con parejas de puntos")
        require(dialog.data is not None and dialog.data.points is not None
                and dialog.data.estimates["projective"].mean < 0.05,
                "Las parejas de puntos deben iniciar el registro cerca de la solución.")
        dialog.deformable.click()
        study = dialog.study
        select(study.scene, "texture")
        wait(window.worker, "el registro no paramétrico")
        estimate = study.data.estimates["demons"] if study.data is not None else None
        require(estimate is not None and estimate.mean < 0.1 and estimate.folded == 0,
                "Los demonios deben recuperar la deformación sin plegarse.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "El registro modificó el resultado previo.")


def panorama(window):
    previous = window.experiment.state.result
    window.panorama_action.trigger()
    dialog = window.panorama
    try:
        # El mural reemplaza a la entrada, que puede no tener esquinas suficientes.
        select(dialog.scene, "figures")
        wait(window.worker, "la panorámica del mural")
        data = dialog.data
        require(data is not None and data.estimates["deformable"].mean < 0.2,
                "La corrección local debe acertar en los puntos de control.")
        require(data.estimates["projective"].mean > 1, "La homografía no explica la deformación.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "La panorámica modificó el resultado previo.")


def classes(window):
    previous = window.experiment.state.result
    window.classes_action.trigger()
    dialog = window.classes
    try:
        wait(window.worker, "las clases de la entrada")
        select(dialog.scene, "figures")
        wait(window.worker, "las clases de la escena")
        data = dialog.data
        require(data is not None, "Faltan las clases de la escena.")
        score = {name: sum(e.scores) / len(e.scores) for name, e in data.estimates.items()}
        require(score["mixture"] > 0.9 and score["otsu"] < 0.5,
                "La mezcla debe separar las clases que Otsu confunde.")
        require(data.criteria.index(min(data.criteria)) == 3, "El BIC debe elegir cuatro clases.")
        dialog.cut.click()
        study = dialog.study
        wait(window.worker, "el corte mínimo")
        require(study.data is not None, "Falta el corte mínimo.")
        cut, local = (study.data.estimates[name] for name in ("cut", "icm"))
        require(sum(cut.estimate.scores) / 4 > 0.99 and cut.energy.total < local.energy.total,
                "El corte debe corregir las motas con menos energía que ICM.")
        study.reject()
        dialog.noise.setValue(20)
        wait(window.worker, "las clases con más ruido")
        dialog.merge.click()
        study = dialog.study
        wait(window.worker, "la unión de regiones")
        require(study.data is not None, "Falta la unión de regiones.")
        merged = study.data.estimates["energy"]
        require(len(merged.sizes) == study.field.known == 7
                and sum(merged.estimate.scores) / 4 > 0.99,
                "La unión debe recuperar las siete regiones de la escena.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "Las clases modificaron el resultado previo.")


def shapes(window):
    previous = window.experiment.state.result
    window.shapes_action.trigger()
    dialog = window.shapes
    try:
        # Una entrada sin figuras completas también debe responder.
        select(dialog.scene, "figures")
        wait(window.worker, "las figuras de prueba")
        data = dialog.data
        require(data is not None and data.chosen == "invariant",
                "La validación debe elegir las medidas que no dependen del giro.")
        require(data.estimates["invariant"].test > 0.95 and data.estimates["box"].test < 0.8,
                "El giro debe afectar solo a las medidas de la caja.")
        dialog.unknown.click()
        wait(window.worker, "las figuras desconocidas")
        study = dialog.study
        require(study.data is not None, "Falta el rechazo de figuras desconocidas.")
        found = study.data.estimates["neighbors"]
        require(found.refused > 60 and found.correct >= 65,
                "El umbral debe rechazar las desconocidas sin perder las conocidas.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "Las figuras modificaron el resultado previo.")


def digits(window):
    previous = window.experiment.state.result
    window.digits_action.trigger()
    dialog = window.digits
    try:
        select(dialog.scene, "figures")
        wait(window.worker, "los dígitos de prueba")
        data = dialog.data
        require(data is not None and data.estimates["neighbors"].test > 0.95,
                "Los vecinos deben leer la letra de personas nuevas.")
        require(data.estimates["centers"].test < 0.9, "Un centro por dígito no cubre los estilos.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "Los dígitos modificaron el resultado previo.")


def network(window):
    previous = window.experiment.state.result
    window.network_action.trigger()
    dialog = window.network
    try:
        select(dialog.scene, "figures")
        wait(window.worker, "la red neuronal")
        data = dialog.data
        require(data is not None and data.trained.gap < 1e-8,
                "Los gradientes deben coincidir con las diferencias finitas.")
        require(data.estimate.test > 0.92, "La red debe leer la letra de personas nuevas.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "La red modificó el resultado previo.")


def convolution(window):
    previous = window.experiment.state.result
    window.convolution_action.trigger()
    dialog = window.convolution
    try:
        select(dialog.scene, "figures")
        wait(window.worker, "la red convolucional")
        data = dialog.data
        require(data is not None and data.trained.gap < 1e-8,
                "Los gradientes deben coincidir con las diferencias finitas.")
        dialog.shift.setValue(1)
        wait(window.worker, "la prueba desplazada")
        require(min(data.estimate.test, dialog.data.estimate.test) > 0.93,
                "Desplazar la prueba una columna no debe cambiar el acierto.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous,
            "La red convolucional modificó el resultado previo.")


def faces(window):
    previous = window.experiment.state.result
    window.faces_action.trigger()
    dialog = window.faces
    try:
        wait(window.worker, "los rostros sintéticos")
        data = dialog.data
        require(data is not None, "Falta la verificación de rostros.")
        mouth, eyes, fixed = (data.estimates[name].refused for name in ("mouth", "eyes", "fixed"))
        require(mouth < eyes < fixed, "Alinear con más puntos debe rechazar menos parejas correctas.")
        dialog.error.setValue(0)
        wait(window.worker, "los puntos exactos")
        best = dialog.data.estimates["mouth"]
        require(best.refused < 0.03 and best.accepted < 0.03,
                "Con puntos exactos la verificación debe fallar en menos del 3 %.")
        dialog.gallery.click()
        wait(window.worker, "la galería")
        study = dialog.study
        require(study.data is not None, "Falta la identificación en la galería.")
        found = study.data.estimates["weighted"]
        require(found.first == study.data.known and found.intruders <= 6,
                "Con puntos exactos la primera persona debe ser siempre la correcta.")
        study.reject()
        dialog.photos.click()
        require(dialog.study.data is None and "Elige la carpeta" in dialog.study.summary.text(),
                "Las fotografías deben pedir una carpeta local.")
        dialog.study.reject()
        dialog.network.click()
        wait(window.worker, "la red que compara rostros")
        found = dialog.study.data
        require(found is not None and found.trained.gap < 1e-6, "Los gradientes de la red no coinciden.")
        require(2 * found.estimates["network"].refused < found.estimates["whole"].refused,
                "La red debe rechazar menos de la mitad que el recorte completo.")
    finally:
        dialog.reject()
    require(window.experiment.state.result is previous, "Los rostros modificaron el resultado previo.")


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
        with practice("1B · Representación RGB y PPM P3"):
            representation(window, original)
        window.experiment_button.click()
        panel = window.experiment
        with practice("2 · Brillo, negativo y cadena"):
            chain(panel, original)
        with practice("3 · Intensidad e histogramas"):
            intensity(panel, original)
        with practice("4 · Vecindades y bordes"):
            neighborhoods(panel, original)
        with practice("5 · Geometría e interpolación"):
            geometry(panel, original)
        with practice("5B · Mapeos, log-polar y homografía"):
            geometry_study(panel, original)
        with practice("7 · Convolución y correlación"):
            kernels(panel, original)
        with practice("7B · Señales y sistemas"):
            signals(window, original)
        with practice("7C · Correlación y convolución"):
            sequence_sums(window, original)
        with practice("7D · Suavizado y derivadas espaciales"):
            spatial_derivatives(window, original)
        with practice("7E · Imágenes integrales y rectángulos"):
            integral_regions(window, original)
        with practice("8 · FFT, DFT e inversa"):
            fourier(window, original)
        with practice("9 · Filtrado espacial y frecuencial"):
            filtering(window)
        with practice("9D · Mediana y morfología"):
            local_filters(window)
        with practice("10 · Registro paramétrico"):
            registration(window)
        with practice("11 · Estereoscopía y profundidad"):
            stereo(window)
        with practice("11B · Cámara y calibración"):
            camera(window)
        with practice("12 · Flujo óptico y Lucas–Kanade"):
            flow(window)
        with practice("13 · Umbral, regiones y semillas"):
            segmentation(window)
        with practice("14A · Puntos y tensor de estructura"):
            corners(window)
        with practice("14B · Bordes e histéresis"):
            edges(window)
        with practice("14C · Rectas con Hough"):
            lines(window)
        with practice("14D · Círculos con Hough"):
            circles(window)
        with practice("15A · Regularización y métodos"):
            regularization(window)
        with practice("15B · Datos incompletos"):
            incomplete(window)
        with practice("15C · Bordes conservados"):
            edge_preserving(window)
        with practice("16 · Flujo denso de Horn y multiescala"):
            horn(window)
        with practice("17 · Registro proyectivo y no paramétrico"):
            parametric(window)
        with practice("17C · Panorámica"):
            panorama(window)
        with practice("18 · Clases, corte mínimo y unión de regiones"):
            classes(window)
        with practice("19 · Reconocimiento de figuras"):
            shapes(window)
        with practice("20 · Dígitos manuscritos"):
            digits(window)
        with practice("20B · Perceptrón multicapa"):
            network(window)
        with practice("20C · Red convolucional"):
            convolution(window)
        with practice("21A–21D · Rostros, galería y red"):
            faces(window)
        require(not errors and np.array_equal(window.session.original, original),
                "Hubo errores o cambió el original.")
    finally:
        window.close()
        app.processEvents()


if __name__ == "__main__":
    main()
