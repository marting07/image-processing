"""Espera acotada que mantiene activo el bucle de eventos de Qt."""

from time import monotonic

from PyQt6.QtTest import QTest


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def wait(worker, stage):
    deadline = monotonic() + 180
    while worker.future is not None:
        require(monotonic() < deadline, f"Tiempo agotado durante {stage}.")
        QTest.qWait(10)
