"""Prácticas 1D. Las trazas conservan signo y precisión, incluso fuera de 0–255."""

from dataclasses import dataclass
from fractions import Fraction

from image_processing.operations import signals, systems


@dataclass(frozen=True)
class Graph:
    axis: tuple[float, ...]
    names: tuple[str, ...]
    series: tuple[tuple[float, ...], ...]
    unit: str = "n"


@dataclass(frozen=True)
class Study:
    source: Graph
    result: Graph
    formula: str
    detail: str
    # Cada muestra de abajo corresponde a este número de pasos de la curva superior.
    stride: int = 1


def _pair(values, outputs, names, formula, detail, *, first=0, inputs=("x",)):
    axis = tuple(range(first, first + len(values[0])))
    return Study(Graph(axis, inputs, values), Graph(axis, names, outputs), formula, detail)


def transform(values, method):
    """El dominio es el segmento visible, con reposo inicial y ceros fuera de él."""
    if method == "parity":
        even, odd = signals.parity(values)
        error = max(abs(a + b - v) for a, b, v in zip(even, odd, values))
        return _pair((values,), (even, odd), ("Par", "Impar"), "x[n] = p[n] + i[n]",
                     f"Reflexión sobre el centro del tramo. Error máximo al sumar las partes · {error:g}.",
                     first=-(len(values) // 2))
    if method == "difference":
        result = systems.difference(values)
        formula = "y[n] = x[n] − x[n−1]"
        detail = "Los saltos positivos indican aumentos de intensidad. El primer valor usa x[−1] = 0."
    elif method == "mean":
        result = systems.gain(systems.moving_sum(values, 2), 1/3)
        formula = "y[n] = (x[n] + x[n−1] + x[n−2]) / 3"
        detail = "Media causal de tres muestras. Las dos anteriores al tramo valen cero."
    elif method == "recurrence":
        result = systems.recurrence(values)
        formula = "y[n] = x[n] + y[n−1] / 4"
        detail = "Estado inicial y[−1] = 0. La salida puede superar 255 sin saturarse."
    elif method == "threshold":
        result = systems.threshold(values, 128)
        formula = "y[n] = 1 si x[n] ≥ 128, 0 en otro caso"
        detail = "El umbral conserva dos niveles. Distintos valores de entrada pueden dar la misma salida."
    else:
        raise ValueError("Operador desconocido.")
    return _pair((values,), (result,), ("y",), formula, detail)


def wave(kind, step_ms, amplitude=1, frequency=1, phase=0):
    """Eje temporal denso y rejilla discreta alineada. El impulso discreto usa masa."""
    interval = Fraction(step_ms, 1000)
    if interval <= 0:
        raise ValueError("El intervalo debe ser positivo.")
    dt = float(interval)
    indices = range(-20, 21)
    names = ("x",)
    if kind == "period":
        frequency = Fraction(1, 10)
        period = signals.discrete_period(frequency, interval)
        if period > 200:
            raise ValueError("El ejemplo admite hasta 200 muestras por periodo.")
        indices = range(2 * period + 1)
        formula = "x(t) = cos(0.2πt)"
        detail = (f"Periodo continuo · 10 s. Avance · {frequency * interval} de vuelta por muestra. "
                  f"Periodo discreto · {period} muestras en {period * dt:g} s.")
        def evaluate(t):
            return signals.sinusoid(t, 1, float(frequency), 0)
    elif kind == "cos":
        formula = "x(t) = A cos(2πft + φ)"
        detail = f"Periodo continuo · {1 / frequency:.5g} s. La fase se mide en radianes."
        def evaluate(t):
            return signals.sinusoid(t, amplitude, frequency, phase)
    elif kind == "complex":
        names = ("Real", "Imaginaria")
        formula = "exp(j2πft) = cos(2πft) + j sen(2πft)"
        detail = f"Módulo unitario en todo instante. Periodo · {1 / frequency:.5g} s."
        def evaluate(t):
            return signals.exponential(t, frequency)
    elif kind == "impulse":
        formula = "Pulso de área 1  →  δ[n]"
        detail = ("El rectángulo aproxima a Dirac. Su ancho es Δt y su altura 1/Δt. "
                  "Abajo se representa la masa de cada intervalo, con δ[0] = 1.")
        def evaluate(t):
            return signals.pulse(t, dt)
    elif kind == "step":
        formula = "u(0) = 1     ·     u[n] − u[n−1] = δ[n]"
        detail = "El escalón incluye el origen. La diferencia entre muestras consecutivas aísla el salto."
        evaluate = signals.step
    else:
        raise ValueError("Señal desconocida.")

    stride = 16
    dense = range(indices.start * stride, (indices.stop - 1) * stride + 1)
    times = tuple(i * (dt / stride) for i in dense)
    curve = signals.sample(evaluate, dense, dt / stride)
    if kind == "complex":
        traces = (tuple(z.real for z in curve), tuple(z.imag for z in curve))
    else:
        traces = (curve,)
    samples = tuple(row[::stride] for row in traces)
    discrete = names
    if kind == "impulse":
        samples = (tuple(signals.delta(n) for n in indices),)
        discrete = ("δ",)
    elif kind == "step":
        samples += (systems.difference(samples[0]),)
        discrete = ("u", "Diferencia")
    return Study(Graph(times, names, traces, "t (s)"),
                 Graph(tuple(indices), discrete, samples), formula, detail, stride)


def probe(case, length=12):
    """Pares de recorridos o de entradas para contrastar propiedades de sistemas."""
    x = tuple(float(1 + i % 4) for i in range(length))
    if case in ("gain", "clip"):
        doubled = systems.gain(x, 2)
        if case == "clip":
            doubled = systems.clip(doubled, 0, 4)
        restored = systems.gain(doubled, 0.5)
        error = max(abs(a-b) for a, b in zip(x, restored))
        return _pair((x,), (doubled, restored), ("Salida", "Mitad de la salida"),
                     "x → 2x → x" if case == "gain" else "x → mín(2x, 4) → salida / 2",
                     f"Error máximo al invertir · {error:g}. Comprueba si se distinguen x = 3 y x = 4.")
    if case in ("delay", "advance"):
        k = length // 2
        z = x[:k+1] + (7.0,) * (length-k-1)
        delay = 1 if case == "delay" else -1
        return _pair((x, z), (systems.shift(x, delay), systems.shift(z, delay)), ("T(x)", "T(z)"),
                     "y[n] = x[n−1]" if delay > 0 else "y[n] = x[n+1]",
                     f"Entradas iguales hasta n = {k} inclusive. Compara las dos salidas en ese índice.",
                     inputs=("x", "z"))
    if case == "stability":
        ones = (1.0,) * length
        return _pair((ones,), (systems.moving_sum(ones, 2), systems.accumulate(ones)),
                     ("Suma móvil", "Acumulador"), "x[n] = 1   para n ≥ 0",
                     f"La suma móvil está acotada por 3. El acumulador llega a {length} y crece con la longitud.")
    if case in ("linear", "nonlinear"):
        z = systems.shift(x)
        op = systems.difference if case == "linear" else lambda v: systems.threshold(v, 3)
        def add(a, b):
            return tuple(u + v for u, v in zip(a, b))
        return _pair((x, z), (op(add(x, z)), add(op(x), op(z))), ("T(x+z)", "T(x)+T(z)"),
                     "Primera diferencia" if case == "linear" else "Umbral en 3",
                     "Una discrepancia refuta la aditividad. La igualdad en un caso no prueba linealidad.",
                     inputs=("x", "z"))
    if case == "series":
        impulse = tuple(signals.delta(n-1) for n in range(length))
        return _pair((impulse,), (systems.recurrence(impulse), systems.geometric_sum(impulse)),
                     ("Recurrencia", "Serie"), "y[n] = x[n] + y[n−1] / 4",
                     "Con y[−1] = 0 y δ[n−1], la salida vale 0 en n = 0 y (1/4)ⁿ⁻¹ desde n = 1.")
    if case in ("matrix", "repeat"):
        x = (2, 5, 1)
        matrix = (((1, 0, 0), (-1, 1, 0), (0, -1, 1)) if case == "matrix"
                  else ((1, 0, 0),) * 3)
        def op(v):
            return systems.apply_matrix(matrix, v)
        formula = "A · Diferencia" if case == "matrix" else "A · Repetir la primera muestra"
        detail = "AD = DA" if systems.commutes(matrix) else "AD ≠ DA"
    elif case == "fixed":
        def op(v):
            return systems.accumulate(v, start=1)
        formula, detail = "Suma desde k = 1 hasta n", "El límite fijo descarta la primera muestra."
    elif case == "moving":
        def op(v):
            return systems.moving_sum(v, lag=2)
        formula, detail = "Suma desde k = n−2 hasta n", "Los límites se desplazan con n."
    elif case == "difference":
        op = systems.difference
        formula, detail = "y[n] = x[n] − x[n−1]", "La diferencia conmuta con el retardo."
    else:
        raise ValueError("Caso desconocido.")
    return _pair((x,), systems.shift_paths(op, x), ("T(Dx)", "D(Tx)"), formula,
                 f"D retrasa una muestra y rellena con cero. {detail}")
