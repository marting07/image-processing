"""Lectura común de métricas de compresión en el laboratorio."""

from math import isinf


def metrics_text(result):
    energy = "—" if result.energy is None else f"{100 * result.energy:.5f} %"
    psnr = "∞" if isinf(result.psnr) else f"{result.psnr:.2f}"
    return (f"RMSE {result.rmse:.4g}    ·    PSNR {psnr} dB\n"
            f"Máximo {result.maximum:.4g}    ·    Energía retenida {energy}")
