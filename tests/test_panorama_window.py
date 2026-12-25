"""Panorámica desde el menú de Visión II."""

import os
from pathlib import Path
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from image_processing.adapters.images import read_image, to_qimage
from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from image_processing.lab.panorama import mural
from validation.checks import wait
from validation.reference import select


class PanoramaWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_scene_views_files_and_saving(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(64, 64))
        win.panorama_action.trigger()
        d = win.panorama
        d.count.setValue(2)
        select(d.scene, "figures")
        wait(win.worker, "la panorámica")
        self.assertIn("2 fotos", d.info.text())
        self.assertIn("puntos de control", d.summary.text())
        self.assertTrue(d.side.isHidden())
        shape = d.data.estimates["projective"].layout.shape
        d.frames[0].pixelSelected.emit(shape[1] // 2, shape[0] // 2)
        self.assertIn("Foto 1", d.readout.text())
        self.assertEqual(len(d.frames[0].outlines), 2)
        self.assertFalse(d.grab().isNull())
        d.marks.setChecked(False)
        self.assertFalse(d.frames[0].outlines)
        data = d.data
        select(d.view, "deformable")
        self.assertIs(d.data, data)
        self.assertEqual([f.isHidden() for f in d.frames], [True, False, True, True])

        with tempfile.TemporaryDirectory() as folder:
            d.save_to(str(Path(folder, "salida")))
            saved = read_image(str(Path(folder, "salida.png")))
            self.assertTrue((saved == data.estimates["deformable"].panorama).all())
            image = mural()[:160]
            paths = [str(Path(folder, name)) for name in ("a2.png", "a10.png")]
            for k, path in enumerate(paths):
                to_qimage(image[:, 100 * k:100 * k + 200].copy()).save(path)
            d.set_files(paths[:1])
            self.assertIn("Elige entre 2 y 7", d.status.text())
            d.set_files(paths[::-1])
            self.assertFalse(d.save.isEnabled())
            wait(win.worker, "las fotos propias")
        self.assertEqual(d.paths, tuple(paths))
        self.assertIn("Fotos propias", d.info.text())
        self.assertFalse(d.side.isHidden())
        self.assertTrue(d.count.isHidden())
        self.assertNotIn("Control", d.table.text())
        height, width = d.data.estimates["projective"].layout.shape
        self.assertTrue(abs(width - 300) <= 2 and abs(height - 160) <= 2)


if __name__ == "__main__":
    unittest.main()
