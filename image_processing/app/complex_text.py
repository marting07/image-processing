"""Formato de valores reales y complejos de los inspectores."""


def number_text(value):
    return f"{value:z.6f}"


def complex_text(real, imag):
    sign = "−" if round(imag, 6) < 0 else "+"
    return f"{number_text(real)} {sign} {number_text(abs(imag))} i"
