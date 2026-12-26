"""Verificación de parejas de rostros sintéticos."""

from PyQt6.QtCore import QSignalBlocker
from PyQt6.QtWidgets import QLabel

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.circle_canvas import CircleCanvas
from image_processing.app.digit_recognition import DigitCards
from image_processing.app.scene_dialog import ModelSwitch, SceneDialog
from image_processing.app.shape_plots import ErrorCurves
from image_processing.app.signal_controls import choice, number
from image_processing.lab.face_verification import (
    COLUMNS, METHODS, PEOPLE, PHOTOS, compare, patch_picture, totals,
)
from image_processing.lab.faces import SIDE


NAMES = {"mouth": "Ojos y boca", "eyes": "Ojos", "fixed": "Sin alinear"}
REFUSED, ACCEPTED, MARK = "#ffb057", "#82aaff", "#65e3cc"


class FacesDialog(ModelSwitch, SceneDialog):
    title = "Verificación de rostros sintéticos"
    brand = "Rostros 21A"
    known_label = "Rostros sintéticos"
    preparing = "Dibujando las personas…"
    detecting = "Alineando y comparando…"
    linked = 2

    def _inputs(self):
        super()._inputs()
        # La práctica no acepta fotografías. Solo existe la escena sintética.
        with QSignalBlocker(self.scene):
            self.scene.removeItem(self.scene.findData("image"))
        self.noise.setValue(5)

    def _header(self):
        head = super()._header()
        self.scene.hide()
        return head

    def _controls(self):
        self.light = number("Luz lateral máxima en porcentaje", 0, 80, 40, 10)
        self.error = number("Error de los puntos marcados en píxeles", 0, 3, .5, .5)
        self.error.setDecimals(1)
        self.error.setSuffix(" px")
        self.tone = choice("Corrección de intensidad", (
            ("plane", "Plano, media y contraste"), ("mean", "Media y contraste"),
            ("raw", "Ninguna")))
        self.passes = number("Pasadas de suavizado", 0, 8, 2)
        self.admitted = number("Falsas aceptaciones admitidas en validación", 0, 20, 1)
        self.model = choice("Alineación mostrada", tuple(NAMES.items()))
        for spin in (self.light, self.admitted):
            spin.setSuffix(" %")
        self.light.valueChanged.connect(self.calculate)
        for spin in (self.error, self.passes, self.admitted):
            spin.valueChanged.connect(self.detect)
        self.tone.currentIndexChanged.connect(self.detect)
        self.model.currentIndexChanged.connect(self._show_model)
        return (self._row((self.input_fields[1], ("Luz lateral ±", self.light),
                           ("Error de los puntos σ", self.error),
                           ("Admitir hasta", self.admitted))),
                self._row((("Intensidad", self.tone), ("Suavizado", self.passes),
                           ("Alinear por", self.model))))

    def _canvas(self):
        return CircleCanvas()

    def _fill_grid(self, grid):
        self.cards, self.curves = DigitCards(), ErrorCurves()
        self.cards.setAccessibleName("Rostro elegido y sus comparaciones")
        for column, (title, widget) in enumerate((
                ("Rostro elegido y comparaciones", self.cards),
                ("Errores en prueba según el umbral", self.curves))):
            widget.setMinimumSize(160, 135)
            grid.addWidget(QLabel(title, objectName="heading"), 2, column)
            grid.addWidget(widget, 3, column)

    def _fill_side(self, column):
        column.addWidget(QLabel("Errores en prueba", objectName="heading"))
        self.table = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.table)
        legend = QLabel(f"<span style='color:{REFUSED}'>━</span> Misma persona rechazada<br>"
                        f"<span style='color:{ACCEPTED}'>━</span> Personas distintas aceptadas",
                        objectName="muted")
        column.addWidget(legend)

    def calculate(self):
        super().calculate()
        for widget in (self.channel_label, self.channel):
            widget.hide()
        self.info.setText(f"{PEOPLE} personas de prueba")

    def _field_job(self):
        return jobs.face_field, (self.light.value() / 100, self.noise.value())

    def _detection_job(self):
        return jobs.face_verification, (self.field, self.error.value(), self.tone.currentData(),
                                        self.passes.value(), self.admitted.value() / 100)

    def _views(self):
        return (("Fotos de prueba y puntos marcados", self.field.plane),
                (f"Recortes comparados · {NAMES[self.model.currentData()]}", self.estimate.view))

    def _show_result(self):
        e, method = self.estimate, self.model.currentData()
        same, different = totals(self.field)
        self.table.setText("\n".join(
            f"{title}   ·   Umbral {o.limit:.2f}\nMisma persona rechazada {100 * o.refused:.1f} %\n"
            f"Distintas aceptadas {100 * o.accepted:.1f} %"
            for title, o in ((NAMES[n], self.data.estimates[n]) for n in NAMES)))
        self.summary.setText(
            f"{NAMES[method]}   ·   Misma persona rechazada: {round(e.refused * same)} de {same} "
            f"parejas   ·   Distintas aceptadas: {round(e.accepted * different)} de {different}")
        self.status.setText("Cada persona tiene cuatro fotos seguidas. El umbral se fija con otras "
                            f"{PEOPLE} personas.")
        self.frames[0].set_circles([
            (place % COLUMNS * SIDE + x, place // COLUMNS * SIDE + y, 1.6, MARK, 1)
            for place, points in enumerate(self.data.points) for x, y in points[:METHODS[method]]])
        self.curves.show_curves(((REFUSED, [(t, refused) for t, _, refused in e.rates]),
                                 (ACCEPTED, [(t, accepted) for t, accepted, _ in e.rates])),
                                e.limit)

    def _start_pixel(self, size):
        return SIDE // 2, SIDE // 2

    def _inspect(self, x, y):
        place, e = y // SIDE * COLUMNS + x // SIDE, self.estimate
        if place >= len(self.field.test):
            self.point.setText(f"Píxel   ·   ({x}, {y})")
            self.readout.setText("Fuera de las fotos")
            self.cards.show_cards(())
            return
        found, tone = compare(self.field, e, place), self.tone.currentData()

        def card(title, item):
            distance, other = item
            sign = "✓" if (distance < e.limit) == (title == "Misma") else "✗"
            return (f"{title} {distance:.2f} {sign}",
                    to_qimage(patch_picture(e.vectors[other], tone)))

        person = self.field.test[place].person + 1
        self.cards.show_cards((
            (f"Persona {person}", to_qimage(patch_picture(e.vectors[place], tone))),
            card("Misma", found.same[0]), card("Misma", found.same[-1]),
            card("Otra", found.different[0]), card("Otra", found.different[1])))
        self.point.setText(f"Persona {person}   ·   Foto {place % PHOTOS + 1}")
        refused = sum(d >= e.limit for d, _ in found.same)
        accepted = sum(d < e.limit for d, _ in found.different)
        self.readout.setText(f"De sus otras fotos se rechazan {refused} de {len(found.same)}\n"
                             f"De otras personas se aceptan {accepted} de {len(found.different)}")
