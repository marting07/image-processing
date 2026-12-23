"""Sumas sobre una recta. El índice de salida y su posición en pantalla son distintos."""

from dataclasses import dataclass

from image_processing.lab.signal_study import Graph
from image_processing.operations.exponential_response import causal_response, periodic_response
from image_processing.operations.sequence_filter import convolve, correlate, indices, maxima, terms


@dataclass(frozen=True)
class SequenceStudy:
    source: Graph
    result: Graph
    formula: str
    detail: str
    peaks: tuple[int, ...] = ()
    kernel: tuple[float, ...] = ()
    method: str = ""
    mode: str = ""

    def products(self, n):
        return terms(self.source.series[0], self.kernel, n, self.method, self.mode)


def sliding(values, kernel, method, mode):
    domain = indices(len(values), len(kernel), method, mode)
    if method == "correlation":
        result = correlate(values, kernel, mode)
        formula = "r[n] = Σ conj(h[k]) x[n+k]"
    else:
        result = convolve(values, kernel, mode)
        formula = "y[n] = Σ h[k] x[n−k]"
    peaks = maxima(result, domain.start)
    shown = ", ".join(str(n) for n in peaks[:6])
    if len(peaks) > 6:
        shown += f"… ({len(peaks)} posiciones)"
    detail = (f"Salida de {domain.start} a {domain.stop - 1}   ·   "
              f"Máximo {result[peaks[0] - domain.start]:g} en n = {shown}")
    return SequenceStudy(
        Graph(tuple(range(len(values))), ("x",), (values,)),
        Graph(tuple(domain), ("r" if method == "correlation" else "y",), (result,)),
        formula, detail, peaks, kernel, method, mode,
    )


def causal(alpha, beta):
    response = causal_response(alpha, beta, 16)
    axis = tuple(range(len(response.x)))
    formula = "y[n] = (n+1) αⁿ" if alpha == beta else "y[n] = (αⁿ⁺¹ − βⁿ⁺¹) / (α − β)"
    return SequenceStudy(
        Graph(axis, ("αⁿ", "βⁿ"), (response.x, response.h)),
        Graph(axis, ("Suma", "Fórmula"), (response.measured, response.predicted)),
        formula, f"Primeras 16 muestras causales   ·   Error máximo {response.residual:.3g}",
    )


def tone(kernel, harmonic):
    response = periodic_response(kernel, 32, harmonic)
    axis = tuple(range(len(response.x)))

    def components(samples):
        return Graph(axis, ("Real", "Imaginaria"),
                     (tuple(z.real for z in samples), tuple(z.imag for z in samples)))

    phase = "indefinida" if response.phase is None else f"{response.phase:.5g} rad"
    detail = (f"Ganancia {response.gain:.5g}   ·   Fase {phase}   ·   "
              f"Error máximo frente a Hx {response.residual:.3g}")
    return SequenceStudy(components(response.x), components(response.measured),
                         "y[n] = H(ω) exp(jωn)", detail)
