"""Multiescala desde el flujo de Horn, con simulación y fotogramas propios."""

import os
from pathlib import Path
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.images import to_qimage
from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class MultiscaleWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_levels_and_shared_frames(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(96, 96))
        win.horn_action.trigger()
        parent = win.horn
        wait(win.worker, "Horn")
        parent.multiscale.click()
        d = parent.study
        wait(win.worker, "multiescala")
        self.assertIn("72 × 72", d.info.text())
        self.assertIn("3 niveles", d.summary.text())
        self.assertEqual((len(d.plot.values), d.plot.unit), (7, "px"))
        d.frames[2].pixelSelected.emit(4, 60)
        self.assertIn("Conocido", d.readout.text())
        field = d.field
        d.levels.setValue(1)
        wait(win.worker, "un nivel")
        self.assertIs(d.field, field)
        self.assertEqual(d.plot.levels, (0, 0))
        self.assertFalse(d.grab().isNull())
        d.back.click()
        self.assertIsNotNone(parent.data)

        with tempfile.TemporaryDirectory() as folder:
            paths = [str(Path(folder, f"toma{k}.png")) for k in (1, 2)]
            for k, path in enumerate(paths):
                plane = np.full((40, 40), 60, dtype=np.uint8)
                plane[12:28, 10 + 3 * k:26 + 3 * k] = 180
                to_qimage(plane).save(path)
            parent.set_files(paths)
            wait(win.worker, "los fotogramas en Horn")
            parent.multiscale.click()
            d = parent.study
            wait(win.worker, "los fotogramas en multiescala")
        self.assertEqual(d.scene.currentData(), "frames")
        self.assertIn("RMSE de brillo", d.summary.text())
        self.assertIn("por el tamaño", d.summary.text())
        self.assertGreater(d.data.flow[20 * 40 + 18][0], 2)
        self.assertFalse(d.grab().isNull())
        select(d.scene, "image")
        self.assertFalse(d.tx.isHidden())


if __name__ == "__main__":
    unittest.main()
