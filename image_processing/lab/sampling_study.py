"""Prácticas de muestreo en el plano activo y controles analíticos de Calderón."""

from dataclasses import dataclass
from math import cos, sqrt, tau

import numpy as np

from image_processing.lab.signal_study import Graph
from image_processing.operations.decimation import Reduced, reduce_plane
from image_processing.operations.fourier import transform1d
from image_processing.operations.geometry import round_sample
from image_processing.operations.replicas import comb_lines, periodic_lines, replicas
from image_processing.operations.sampling import decimate, pulse_train, tone
from image_processing.operations.sinc import interpolate, printed_interpolate, squared_sine, squared_sine_samples


@dataclass(frozen=True)
class Charts:
    first: Graph
    second: Graph
    titles: tuple[str, str]
    summary: str
    explanation: str
    stems: tuple[bool, bool] = (False, False)
    marks: tuple[int, ...] = ()


def region(plane, x, y, size):
    """Mueve la ventana hacia dentro en el borde. Coordenadas relativas al plano."""
    h, w = plane.shape
    if not 0 < size <= min(h, w):
        raise ValueError("El recorte debe caber en el plano.")
    left = min(max(x - size//2, 0), w - size)
    top = min(max(y - size//2, 0), h - size)
    return left, top, plane[top:top+size, left:left+size]


@dataclass(frozen=True)
class Comparison:
    values: Reduced
    smooth: np.ndarray
    difference: np.ndarray


def compare(plane, factor, offset, *, cancelled=None):
    values = reduce_plane(plane, factor, offset, cancelled=cancelled)
    smooth = np.empty_like(values.raw)
    difference = np.empty_like(values.raw)
    for y, line in enumerate(values.filtered):
        for x, level in enumerate(line):
            smooth[y, x] = min(255, max(0, round_sample(float(level))))
            delta = abs(int(values.raw[y, x]) - float(level))
            difference[y, x] = min(255, round_sample(4 * delta))
    return Comparison(values, smooth, difference)


def _magnitude(coefficients):
    return tuple(abs(z) / len(coefficients) for z in coefficients)


def profile_charts(samples, factor, offset, radius, *, spectrum):
    """El mismo eje de frecuencias físicas para las tres DFT, con continua aparte."""
    d = decimate(samples, factor, offset)
    n = len(samples)
    if spectrum:
        original, raw, low = map(_magnitude, (d.original, d.raw_spectrum, d.filtered_spectrum))
        half = len(raw)//2
        return Charts(
            Graph(tuple(range(1, n//2+1)), ("Entrada",), (original[1:n//2+1],), "ciclos / tramo"),
            Graph(tuple(range(1, half+1)), ("Directo", "Prefiltro"),
                  (raw[1:half+1], low[1:half+1]), "ciclos / tramo"),
            ("Antes del diezmado", "Después del diezmado"),
            f"Nuevo límite    {half} ciclos / tramo\nContinua de entrada    {original[0]:.3f}\n"
            f"Directa    {raw[0]:.3f}    ·    Filtrada    {low[0]:.3f}",
            "Magnitud dividida por la longitud de cada DFT. Se muestra el semieje positivo. "
            "El prefiltro excluye el límite. Pulsa una frecuencia para comparar sus amplitudes.",
            (True, True))
    axis = tuple(range(n))
    direct = tuple(interpolate(d.raw, (i-offset)/factor, radius) for i in axis)
    low = tuple(interpolate(d.filtered, (i-offset)/factor, radius) for i in axis)
    hidden = tuple(i for i in axis if (i-offset) % factor)

    def error(curve):
        return sqrt(sum((samples[i]-curve[i])**2 for i in hidden) / len(hidden))

    return Charts(
        Graph(axis, ("Original", "Sinc directa"), (samples, direct), "píxel local"),
        Graph(axis, ("Original", "Sinc con prefiltro"), (samples, low), "píxel local"),
        ("Reconstrucción sin prefiltro", "Reconstrucción con prefiltro"),
        f"RMSE en {len(hidden)} píxeles omitidos\nDirecta    {error(direct):.4f}\n"
        f"Con prefiltro    {error(low):.4f}",
        "El perfil se repite periódicamente. Los aros señalan las posiciones de la rejilla "
        "en la fila original. El error compara solo los puntos que se dejaron fuera.",
        marks=tuple(range(offset, n, factor)))


def nyquist(step, phase):
    """Cuadro 5.4. Misma ventana de 100 muestras al cambiar el intervalo."""
    rate = 150/step
    samples = tone(7.5, rate, phase, 100)
    apparent = 7.5 if rate >= 15 else rate-7.5
    axis = tuple(i/(16*rate) for i in range(16*12+1))
    original = tuple(cos(tau * 7.5*t + phase) for t in axis)
    alias = tuple(cos(tau * apparent*t - phase) for t in axis)
    folded = rate < 15
    at_limit = rate == 15
    condition = "Por debajo" if folded else "En el límite" if at_limit else "Por encima"
    explanation = ("La curva ámbar tiene otra frecuencia y coincide en todos los instantes de muestreo."
                   if folded else "En el límite, una fase π/2 anula todas las muestras."
                   if at_limit else "Los dos picos conjugados se distinguen en la DFT.")
    values = _magnitude(transform1d(samples))
    peak = max(values)
    return Charts(
        Graph(axis, ("7,5 Hz", "Alias") if folded else ("7,5 Hz",),
              (original, alias) if folded else (original,), "tiempo · s"),
        Graph(tuple(k * rate / 100 for k in range(-50, 50)), ("|X| / 100",),
              (values[50:] + values[:50],), "Hz · espectro centrado"),
        ("Coseno y 13 instantes de muestreo", "DFT de 100 muestras"),
        f"{condition} de 2B = 15 Hz\nfₛ = {rate:g} Hz    ·    Aparente {apparent:g} Hz\n"
        + ("Sin señal observable" if peak < 1e-12 else f"Pico normalizado    {peak:.5g}"),
        explanation, (False, True), tuple(range(0, len(axis), 16)))


def comb(period):
    train = pulse_train(150, period)
    values = tuple(abs(z) for z in transform1d(train))
    return Charts(
        Graph(tuple(range(150)), ("p[n]",), (train,)),
        Graph(tuple(range(150)), ("|P[k]|",), (values,), "k"),
        ("Tren periódico de 150 muestras", "Magnitud sin normalizar"),
        f"Periodo    {period} muestras\nPaso espectral    {150//period} casillas\n"
        f"Altura    {max(values):.5g}",
        "La suma de las raíces se anula excepto en los múltiplos de N/T. "
        "En cada pico se suman los N/T impulsos con la misma fase.", (True, True))


def copies(rate):
    axis = tuple(i/4 for i in range(-144, 145))
    data = replicas(axis, 8, rate)
    scaled = tuple(y / rate for y in data.sampled)
    return Charts(
        Graph(axis, ("Banda base",), (data.base,), "Hz"),
        Graph(axis, ("T · Xₚ",), (scaled,), "Hz"),
        ("Espectro triangular · B = 8 Hz", "Suma de las copias normalizada por fₛ"),
        f"T = {1/rate:.5f} s    ·    fₛ = {rate} Hz\nSolapamiento    {data.overlap:g} Hz",
        "La separación es 1/T. Las copias se tocan a 16 Hz y se superponen por debajo. "
        "Al normalizar por fₛ se conserva la altura de cada copia.")


def lines(rate):
    coeffs = {0: 1, 1: .5, -1: .5, 2: -.5j, -2: .5j}
    harmonics = periodic_lines(1/rate, coeffs)
    train = comb_lines(1/rate, 2)
    return Charts(
        Graph(tuple(p.hz for p in harmonics), ("Real", "Imaginaria"),
              (tuple(p.weight.real for p in harmonics), tuple(p.weight.imag for p in harmonics)), "Hz"),
        Graph(tuple(p.hz for p in train), ("Peso",), (tuple(p.weight.real for p in train),), "Hz"),
        ("Serie de 1 + cos(2πfₛt) + sen(4πfₛt)", "Peine de Dirac · cinco líneas centrales"),
        f"Periodo T = {1/rate:.5f} s\nPaso    {rate} Hz\nPeso del peine    {rate} s⁻¹",
        "Se representan pesos de impulsos en Hz. El tren continuo tiene infinitas líneas. "
        "La DFT finita del tren discreto usa índices enteros.", (True, True))


def sinc_example(period, radius):
    samples = squared_sine_samples(period)
    axis = tuple(i/16 for i in range(129))
    exact = tuple(squared_sine(t*period) for t in axis)
    if radius is None:
        restored = tuple(printed_interpolate(samples, t) for t in axis)
        hint = "Ventana fija de los apuntes, con índices de −384 a 383. Compara t/T = 1,5 con el radio 384."
    else:
        restored = tuple(interpolate(samples, t, radius) for t in axis)
        hint = "Los aros son muestras conocidas. En t/T = 1,5 compara la suma truncada con la señal exacta."
    errors = tuple(abs(a-b) for a, b in zip(exact, restored, strict=True))
    between = [e for i, e in enumerate(errors) if i % 16]
    return Charts(
        Graph(axis, ("Exacta", "Sinc"), (exact, restored), "t / T"),
        Graph(axis, ("Error absoluto",), (errors,), "t / T"),
        ("sen²(10πt) y síntesis truncada", "Error de reconstrucción"),
        f"fₛ = {1/period:g} Hz    ·    B = 10 Hz\nError nodal    {max(errors[::16]):.2e}\n"
        f"Máximo entre nodos    {max(between):.3e}",
        hint,
        marks=tuple(range(0, len(axis), 16)))
