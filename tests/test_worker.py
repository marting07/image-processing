"""Ciclo de vida del proceso real con señales de progreso y datos sintéticos."""

from concurrent.futures import CancelledError
from multiprocessing import active_children, get_start_method
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.jobs import transform
from image_processing.app.worker import Worker


def calculate_until_cancelled(progress):
    """Simula una operación que devuelve un resultado aun después de cancelar."""
    image = np.zeros((64, 64), dtype=np.uint8)
    image = transform(image, "negative", 0)
    (progress / get_start_method()).touch()
    deadline = monotonic() + 15
    try:
        while monotonic() < deadline:
            image = transform(image, "negative", 0)
    except CancelledError:
        return "tardío"
    raise TimeoutError("No llegó la cancelación")


def fail(error):
    raise error


class WorkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.worker = Worker()
        self.results = []
        self.errors = []
        self.worker.failed.connect(self.errors.append)
        self.children = set(active_children())
        self.addCleanup(self.close_worker)

    def wait_for(self, condition):
        deadline = monotonic() + 15
        while not condition() and monotonic() < deadline:
            QTest.qWait(10)
        self.assertTrue(condition(), (self.results, self.errors))

    def close_worker(self):
        self.worker.shutdown()
        self.wait_for(lambda: set(active_children()) <= self.children)

    def start_calculation(self):
        with TemporaryDirectory() as directory:
            progress = Path(directory)
            self.worker.submit(calculate_until_cancelled, (progress,), self.results.append)
            running = self.worker.future
            self.wait_for(lambda: (progress / "spawn").exists() or running.done())
            self.assertFalse(running.done(), self.errors)
            return running

    def test_event_loop_and_latest_request(self):
        running = self.start_calculation()
        ticks = []
        timer = QTimer()
        timer.timeout.connect(lambda: ticks.append(running.done()))
        timer.start(5)
        try:
            self.wait_for(lambda: len(ticks) >= 3)
        finally:
            timer.stop()
        self.assertFalse(any(ticks))
        self.worker.submit(str, ("intermedio",), self.results.append)
        self.worker.submit(str, ("vigente",), self.results.append)
        self.wait_for(lambda: self.worker.future is None)
        self.assertEqual(running.result(timeout=0), "tardío")
        self.assertEqual(self.results, ["vigente"])
        self.assertEqual(self.errors, [])

    def test_discard_removes_pending_and_late_result(self):
        running = self.start_calculation()
        self.worker.submit(str, ("pendiente",), self.results.append)
        self.worker.discard()
        self.wait_for(lambda: self.worker.future is None)
        self.assertEqual(running.result(timeout=0), "tardío")
        self.assertEqual(self.results, [])
        self.assertEqual(self.errors, [])

    def test_errors_and_recovery(self):
        for error, message in (
            (ValueError("Entrada inválida"), "Entrada inválida"),
            (RuntimeError("detalle interno"), "Error de cálculo"),
            (MemoryError(), "No se pudo completar"),
        ):
            with self.subTest(error=type(error)):
                self.worker.submit(fail, (error,), self.results.append)
                self.wait_for(lambda: self.worker.future is None)
                self.assertEqual(len(self.errors), 1)
                self.assertIn(message, self.errors.pop())
                self.worker.submit(os.getpid, (), self.results.append)
                self.wait_for(lambda: self.worker.future is None)
                self.assertEqual(len(self.results), 1)
                self.assertNotEqual(self.results.pop(), os.getpid())
                self.assertEqual(self.errors, [])

    def check_shutdown(self):
        self.worker.submit(str, ("pendiente",), self.results.append)
        self.assertIsNotNone(self.worker.pending)
        self.close_worker()
        self.assertFalse(self.worker.timer.isActive())
        self.assertIsNone(self.worker.future)
        self.assertIsNone(self.worker.pending)
        self.assertIsNone(self.worker.callback)
        self.assertEqual(self.results, [])
        self.assertEqual(self.errors, [])

    def test_shutdown_during_startup(self):
        self.worker.submit(os.getpid, (), self.results.append)
        self.assertTrue(set(active_children()) - self.children)
        self.check_shutdown()

    def test_shutdown_during_calculation(self):
        running = self.start_calculation()
        self.check_shutdown()
        self.assertEqual(running.result(timeout=1), "tardío")
