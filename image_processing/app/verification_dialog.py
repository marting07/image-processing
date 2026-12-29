"""Base de las prácticas que verifican parejas de rostros."""

from PyQt6.QtWidgets import QLabel

from image_processing.adapters.images import to_qimage
from image_processing.app.circle_canvas import CircleCanvas
from image_processing.app.digit_recognition import DigitCards
from image_processing.app.scene_dialog import ModelSwitch
from image_processing.app.shape_plots import ErrorCurves
from image_processing.app.signal_controls import choice, number
from image_processing.app.synthetic_faces import SyntheticFaces
from image_processing.lab.face_verification import (
    COLUMNS, METHODS, compare, patch_picture, totals,
)
from image_processing.lab.faces import SIDE


NAMES = {"mouth": "Ojos y boca", "eyes": "Ojos", "fixed": "Sin alinear"}
REFUSED, ACCEPTED, MARK = "#ffb057", "#82aaff", "#65e3cc"


class VerificationDialog(ModelSwitch, SyntheticFaces):
    """Controles, vistas y resultados comunes a los rostros dibujados y a las fotos."""

    detecting = "Alineando y comparando…"
    linked = 2
    # Métodos que se comparan, con su título.
    names = NAMES

    def _controls(self):
        photo = self._photo_controls()
        self.tone = choice("Corrección de intensidad", (
            ("plane", "Plano, media y contraste"), ("mean", "Media y contraste"),
            ("raw", "Ninguna")))
        self.passes = number("Pasadas de suavizado", 0, 8, 2)
        self.admitted = number("Falsas aceptaciones admitidas en validación", 0, 20, 1)
        self.model = choice("Alineación mostrada", tuple(NAMES.items()))
        self.admitted.setSuffix(" %")
        for spin in (self.error, self.passes, self.admitted):
            spin.valueChanged.connect(self.detect)
        self.tone.currentIndexChanged.connect(self.detect)
        self.model.currentIndexChanged.connect(self._show_model)
        return (self._row((*photo, ("Admitir hasta", self.admitted))),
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

    def _settings(self):
        return self.tone.currentData(), self.passes.value(), self.admitted.value() / 100

    def _views(self):
        return (("Fotos de prueba y puntos marcados", self.field.plane),
                (f"Recortes comparados · {self.names[self.model.currentData()]}", self.estimate.view))

    def _marks(self):
        """Cuántos puntos usa el método mostrado."""
        return METHODS[self.model.currentData()]

    def _picture(self, place):
        """Recorte de una foto de prueba tal como se compara."""
        return to_qimage(patch_picture(self.estimate.vectors[place], self.tone.currentData()))

    def _corner(self):
        """Posición en la foto de la esquina de lo que se muestra."""
        return 0, 0

    def _show_result(self):
        e, method = self.estimate, self.model.currentData()
        same, different = totals(self.field)
        self.table.setText("\n".join(
            f"{title}   ·   Umbral {o.limit:.2f}\nMisma persona rechazada {100 * o.refused:.1f} %\n"
            f"Distintas aceptadas {100 * o.accepted:.1f} %"
            for title, o in ((self.names[n], self.data.estimates[n]) for n in self.names)))
        self.summary.setText(
            f"{self.names[method]}   ·   Misma persona rechazada: {round(e.refused * same)} de {same} "
            f"parejas   ·   Distintas aceptadas: {round(e.accepted * different)} de {different}")
        left, top = self._corner()
        self.frames[0].set_circles([
            (place % COLUMNS * SIDE + x - left, place // COLUMNS * SIDE + y - top, 1.6, MARK, 1)
            for place, points in enumerate(self.data.points) for x, y in points[:self._marks()]
            if 0 <= x - left < SIDE and 0 <= y - top < SIDE])
        self.curves.show_curves(((REFUSED, [(t, refused) for t, _, refused in e.rates]),
                                 (ACCEPTED, [(t, accepted) for t, accepted, _ in e.rates])),
                                e.limit)

    def _person(self, place):
        return self.field.test[place].person + 1

    def _shot(self, place):
        """Orden de la foto entre las de su persona, que van seguidas."""
        photos = self.field.test
        return sum(p.person == photos[place].person for p in photos[:place + 1])

    def _inspect(self, x, y):
        place, e = y // SIDE * COLUMNS + x // SIDE, self.estimate
        if place >= len(self.field.test):
            self._show_empty(x, y)
            return
        found = compare(self.field, e, place)

        def card(title, item):
            distance, other = item
            sign = "✓" if (distance < e.limit) == (title == "Misma") else "✗"
            return f"{title} {distance:.2f} {sign}", self._picture(other)

        person = self._person(place)
        self.cards.show_cards((
            (f"Persona {person}", self._picture(place)),
            card("Misma", found.same[0]), card("Misma", found.same[-1]),
            card("Otra", found.different[0]), card("Otra", found.different[1])))
        self.point.setText(f"Persona {person}   ·   Foto {self._shot(place)}")
        refused = sum(d >= e.limit for d, _ in found.same)
        accepted = sum(d < e.limit for d, _ in found.different)
        self.readout.setText(f"De sus otras fotos se rechazan {refused} de {len(found.same)}\n"
                             f"De otras personas se aceptan {accepted} de {len(found.different)}")
