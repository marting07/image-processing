"""Identificación de rostros sintéticos en una galería."""

from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QLabel, QWidget

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.app.digit_recognition import DigitCards
from image_processing.app.scene_dialog import ModelSwitch
from image_processing.app.shape_plots import ErrorCurves
from image_processing.app.signal_controls import choice, number
from image_processing.app.synthetic_faces import SyntheticFaces
from image_processing.lab.face_identification import (
    AWAY, ENROLL, GALLERIES, HALF, LOST, RIGHT, SHOTS, SIZES, WRONG, outcome, portraits,
)
from image_processing.lab.face_verification import COLUMNS, patch_picture
from image_processing.lab.faces import SIDE


NAMES = {"weighted": "Caras propias ponderadas", "faces": "Caras propias", "whole": "Recorte completo"}
MISSED, TAKEN = "#ffb057", "#82aaff"
MEANING = {RIGHT: "Correcta", LOST: "Inscrita sin reconocer", WRONG: "Nombre equivocado",
           AWAY: "Ausente rechazada"}


class PortraitStrip(QWidget):
    """Rostro medio y primeras caras propias, en dos filas."""

    def __init__(self):
        super().__init__()
        self.setAccessibleName("Rostro medio y primeras caras propias")
        self.setFixedHeight(118)
        self.images = ()

    def show_images(self, images):
        self.images = tuple(images)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        for i, image in enumerate(self.images):
            painter.drawImage(QRectF(i % 5 * 60, i // 5 * 60, 58, 58), image)


class GalleryDialog(ModelSwitch, SyntheticFaces):
    title = "Identificación de rostros sintéticos"
    brand = "Galería 21B"
    known_label = "Rostros sintéticos"
    preparing = "Dibujando las personas y obteniendo las caras propias…"
    detecting = "Buscando en la galería…"
    linked = 2

    def _controls(self):
        self.photos = None
        rows = self._photo_controls()
        self.enrolled = choice("Personas inscritas", tuple((n, str(n)) for n in GALLERIES))
        self.enrolled.setCurrentIndex(GALLERIES.index(HALF))
        self.shots = number("Fotos por persona inscrita", 1, ENROLL, ENROLL)
        self.size_box = choice("Número de caras propias", tuple((n, str(n)) for n in SIZES))
        self.size_box.setCurrentIndex(SIZES.index(40))
        self.admitted = number("Ausentes que se admite aceptar en validación", 0, 50, 5, 5)
        self.admitted.setSuffix(" %")
        self.model = choice("Descripción mostrada", tuple(NAMES.items()))
        self.error.valueChanged.connect(self.calculate)
        for spin in (self.shots, self.admitted):
            spin.valueChanged.connect(self.detect)
        for box in (self.enrolled, self.size_box):
            box.currentIndexChanged.connect(self.detect)
        self.model.currentIndexChanged.connect(self._show_model)
        return (self._row((*rows, ("Admitir hasta", self.admitted))),
                self._row((("Inscritos", self.enrolled), ("Fotos de cada uno", self.shots),
                           ("Caras propias", self.size_box), ("Ver", self.model))))

    def _canvas(self):
        return ImageCanvas()

    def _fill_grid(self, grid):
        self.cards, self.curves = DigitCards(), ErrorCurves()
        self.cards.setAccessibleName("Consulta y personas más parecidas")
        for column, (title, widget) in enumerate((
                ("Consulta y personas más parecidas", self.cards),
                ("Errores en prueba según el umbral", self.curves))):
            widget.setMinimumSize(160, 135)
            grid.addWidget(QLabel(title, objectName="heading"), 2, column)
            grid.addWidget(widget, 3, column)

    def _fill_side(self, column):
        column.addWidget(QLabel("Resultados en prueba", objectName="heading"))
        self.table = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.table)
        names = [f"<span style='color:rgb{color}'>■</span> {name}"
                 for color, name in MEANING.items()]
        frames = f"{names[0]} &nbsp; {names[1]}<br>{names[2]} &nbsp; {names[3]}"
        column.addWidget(QLabel(
            f"{frames}<br><span style='color:{MISSED}'>━</span> Inscritas sin nombre correcto<br>"
            f"<span style='color:{TAKEN}'>━</span> Ausentes aceptadas", objectName="muted"))
        column.addWidget(QLabel("Rostro medio y caras propias", objectName="heading"))
        self.strip = PortraitStrip()
        column.addWidget(self.strip)

    def _field_job(self):
        return jobs.gallery_field, (self.light.value() / 100, self.noise.value(),
                                    self.error.value(), self.photos)

    def _receive_field(self, field):
        self.photos = field.scene
        self.strip.show_images(to_qimage(p) for p in portraits(field.components, 9))
        super()._receive_field(field)

    def _detection_job(self):
        return jobs.face_identification, (self.field, self.enrolled.currentData(),
                                          self.shots.value(), self.size_box.currentData(),
                                          self.admitted.value() / 100)

    def _shape(self):
        return self.data.plane.shape

    def _views(self):
        return (("Consultas de prueba", self.data.plane),
                (f"Respuesta · {NAMES[self.model.currentData()]}", self.estimate.view))

    def _show_result(self):
        d, e = self.data, self.estimate
        self.info.setText(f"{d.known} consultas de inscritos y {d.strange} de ausentes")
        self.table.setText("\n".join(
            f"{title}\nPrimera correcta {100 * o.first / d.known:.0f} %   ·   Con umbral "
            f"{100 * o.right / d.known:.0f} %\nAusentes aceptadas {100 * o.intruders / d.strange:.0f} %"
            for title, o in ((NAMES[n], d.estimates[n]) for n in NAMES)))
        self.summary.setText(
            f"{NAMES[self.model.currentData()]}   ·   Inscritas bien nombradas: {e.right} de "
            f"{d.known}   ·   Mal nombradas: {e.confused}   ·   Ausentes aceptadas: "
            f"{e.intruders} de {d.strange}")
        self.status.setText("Tres consultas seguidas por persona, primero las inscritas. Las caras "
                            "propias y el umbral salen de otras personas.")
        self.curves.show_curves(((MISSED, [(t, missed) for t, missed, _ in e.rates]),
                                 (TAKEN, [(t, taken) for t, _, taken in e.rates])), e.limit)

    def _inspect(self, x, y):
        place, e = y // SIDE * COLUMNS + x // SIDE, self.estimate
        if place >= len(e.answers):
            self._show_empty(x, y)
            return
        answer, patches = e.answers[place], self.field.test[0]
        who = answer.place // SHOTS

        def picture(index):
            return to_qimage(patch_picture(patches[index], "plane"))

        self.cards.show_cards((
            ("Consulta", picture(answer.place)),
            *((f"N.º {found + 1}   ·   {distance:.2f}", picture(index))
              for distance, found, index in answer.nearest[:4])))
        self.point.setText(f"Persona {who + 1}   ·   {'Inscrita' if who < HALF else 'Ausente'}")
        distance, found, _ = answer.nearest[0]
        sign = "<" if distance < e.limit else "≥"
        self.readout.setText(f"La más parecida · N.º {found + 1}\nDistancia {distance:.2f} {sign} "
                             f"{e.limit:.2f}\n{MEANING[outcome(answer, e.limit)]}")
