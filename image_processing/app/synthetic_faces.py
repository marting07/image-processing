"""Base de las prácticas con rostros sintéticos, que no aceptan fotografías."""

from PyQt6.QtCore import QSignalBlocker

from image_processing.app.scene_dialog import SceneDialog
from image_processing.app.signal_controls import number
from image_processing.lab.faces import SIDE


class SyntheticFaces(SceneDialog):
    def _inputs(self):
        super()._inputs()
        # Solo existe la escena sintética.
        with QSignalBlocker(self.scene):
            self.scene.removeItem(self.scene.findData("image"))
        self.noise.setValue(5)

    def _header(self):
        head = super()._header()
        self.scene.hide()
        return head

    def _photo_controls(self):
        """Ruido, luz y error de los puntos."""
        self.light = number("Luz lateral máxima en porcentaje", 0, 80, 40, 10)
        self.light.setSuffix(" %")
        self.error = number("Error de los puntos marcados en píxeles", 0, 3, .5, .5)
        self.error.setDecimals(1)
        self.error.setSuffix(" px")
        self.light.valueChanged.connect(self.calculate)
        return (self.input_fields[1], ("Luz lateral ±", self.light),
                ("Error de los puntos σ", self.error))

    def calculate(self):
        super().calculate()
        for widget in (self.channel_label, self.channel):
            widget.hide()
        self.info.clear()

    def _start_pixel(self, size):
        return SIDE // 2, SIDE // 2

    def _show_empty(self, x, y):
        """La última fila de fotos puede tener espacios vacíos."""
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        self.readout.setText("Fuera de las fotos")
        self.cards.show_cards(())
