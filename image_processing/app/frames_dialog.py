"""Prácticas sobre un par de imágenes, simulado o leído de dos archivos."""

from PyQt6.QtCore import QSignalBlocker
from PyQt6.QtWidgets import QFileDialog, QPushButton

from image_processing.adapters.images import IMAGE_FILTER, to_qimage
from image_processing.adapters.sequence import ordered
from image_processing.app.scene_dialog import SceneDialog


class FramesDialog(SceneDialog):
    known_label = "Escena conocida"
    largest = 256
    # Controles de la simulación, ocultos con archivos propios.
    simulation = ()

    def _inputs(self):
        super()._inputs()
        self.paths = ()
        self.noise.setValue(0)

    def _header(self):
        head = super()._header()
        self.open_frames = QPushButton("Abrir dos fotogramas…")
        self.open_frames.setAutoDefault(False)
        self.open_frames.clicked.connect(self._open)
        head.insertWidget(head.count() - 3, self.open_frames)
        return head

    def _open(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Dos fotogramas", "", IMAGE_FILTER)
        if paths:
            self.set_files(paths)

    def set_files(self, paths):
        """Los dos archivos se ordenan por nombre y se añaden como una escena más."""
        if len(paths) != 2:
            self.status.setText("Elige exactamente dos fotogramas.")
            return
        self._use_frames(ordered(paths))
        self.calculate()

    def _use_frames(self, paths):
        self.paths = paths
        with QSignalBlocker(self.scene):
            if self.scene.findData("frames") < 0:
                self.scene.addItem("Fotogramas", "frames")
            self.scene.setCurrentIndex(self.scene.findData("frames"))

    def _share(self, study):
        # La otra práctica nace sin la escena de los archivos.
        if self.scene.currentData() == "frames":
            study._use_frames(self.paths)

    def calculate(self):
        super().calculate()
        simulated = self.scene.currentData() != "frames"
        for widget in (self.channel_label, self.channel):
            widget.hide()
        for widget in self.simulation:
            widget.setVisible(simulated)

    def _describe(self):
        height, width = self.field.plane.shape
        origin = {"image": self.source, "figures": "Escena sintética",
                  "texture": "Textura sintética"}.get(self.scene.currentData(), "Fotogramas propios")
        self.info.setText(f"{origin}   ·   Gris   ·   {width} × {height}")


class ModelsDialog(FramesDialog):
    """Varios modelos se ajustan a la vez. El selector model solo cambia la vista."""

    @property
    def estimate(self):
        return self.data.estimates[self.model.currentData()]

    def _show_model(self):
        if self.data is None:
            return
        for frame, label, (title, array) in zip(self.frames, self.labels, self._views(), strict=True):
            label.setText(title)
            frame.setAccessibleName(title)
            frame.set_image(to_qimage(array), reset=False)
        self._show_result()
        self._inspect(*self.pixel)
