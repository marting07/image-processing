"""Recorrido del modelo de cámara y de la calibración desde puntos 3D–2D."""

from math import hypot

from PyQt6.QtCore import QSignalBlocker, Qt
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDoubleSpinBox, QHBoxLayout, QLabel, QPushButton, QSpinBox,
    QStackedWidget, QVBoxLayout, QWidget,
)

from image_processing.app.camera_view import CameraView
from image_processing.lab.camera_study import SCENES, SENSOR, calibrate, model_view, point_count


def _label(text="", style="muted"):
    label = QLabel(text, objectName=style)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label


def _numbers(values):
    # Sumar cero evita mostrar "-0".
    return "   ".join(f"{v + 0.0:.6g}" for v in values)


def _matrix(rows):
    return "\n".join(_numbers(row) for row in rows)


def _field(box, name, low, high, value, suffix=""):
    control = box()
    control.setAccessibleName(name)
    control.setRange(low, high)
    control.setValue(value)
    control.setSuffix(suffix)
    control.setKeyboardTracking(False)
    return control


class CameraDialog(QDialog):
    """Usa escenas propias. No lee ni modifica la imagen de la sesión."""

    chosen = None

    def __init__(self, image, worker, source, parent, *, experimenting):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Cámara 11B")
        self.resize(1190, 800)
        self.data = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        top = QHBoxLayout()
        top.addWidget(QLabel("Cámara", objectName="brand"))
        self.mode = QComboBox()
        self.mode.setAccessibleName("Práctica de cámara")
        self.mode.addItem("Modelo proyectivo", "model")
        self.mode.addItem("Calibración 3D–2D", "fit")
        top.addWidget(self.mode)
        top.addStretch()
        top.addWidget(_label("Escenas sintéticas. La imagen de la sesión no cambia."))
        layout.addLayout(top)

        self.options = QStackedWidget()
        self.options.addWidget(self._model_options())
        self.options.addWidget(self._fit_options())
        self.options.setSizePolicy(self.options.sizePolicy().horizontalPolicy(),
                                   self.options.sizePolicy().Policy.Maximum)
        layout.addWidget(self.options)

        body = QHBoxLayout()
        body.setSpacing(12)
        self.view = CameraView()
        self.view.pointSelected.connect(self._select)
        body.addWidget(self.view, 1)
        side = QVBoxLayout()
        panel = QWidget()
        panel.setFixedWidth(390)
        panel.setLayout(side)
        side.setContentsMargins(0, 0, 0, 0)
        self.metrics = _label(style="note")
        self.sample = _label(style="note")
        self.legend = _label()
        for widget in (self.metrics, self.sample, self.legend):
            widget.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            side.addWidget(widget)
        side.addStretch()
        body.addWidget(panel)
        layout.addLayout(body, 1)

        footer = QHBoxLayout()
        self.status = _label()
        footer.addWidget(self.status, 1)
        close = QPushButton("Volver")
        close.setAutoDefault(False)
        close.clicked.connect(self.reject)
        footer.addWidget(close)
        layout.addLayout(footer)
        self.mode.currentIndexChanged.connect(self._change_mode)

    def _model_options(self):
        panel = QWidget()
        row = QHBoxLayout(panel)
        row.setContentsMargins(0, 0, 0, 0)
        self.focal = _field(QDoubleSpinBox, "Focal en milímetros", 1, 30, 7, " mm")
        self.distance = _field(QSpinBox, "Distancia al cubo", 1000, 20000, 3500, " mm")
        self.angle = _field(QSpinBox, "Giro del cubo", -180, 180, 30, "°")
        self.baseline = _field(QSpinBox, "Base estéreo", 1, 500, 60, " mm")
        for name, control in (("Focal", self.focal), ("Distancia", self.distance),
                              ("Giro", self.angle), ("Base", self.baseline)):
            row.addWidget(QLabel(name))
            row.addWidget(control)
            control.valueChanged.connect(self.calculate)
        row.addStretch()
        return panel

    def _fit_options(self):
        panel = QWidget()
        row = QHBoxLayout(panel)
        row.setContentsMargins(0, 0, 0, 0)
        self.scene = QComboBox()
        self.scene.setAccessibleName("Escena de calibración")
        for key, text in SCENES:
            self.scene.addItem(text, key)
        self.noise = _field(QDoubleSpinBox, "Ruido en píxeles", 0, 5, 0.5, " px")
        self.noise.setSingleStep(0.1)
        self.reserved = _field(QSpinBox, "Puntos reservados", 0, 21, 4)
        self.amplify = QPushButton("Ampliar residuos ×20", checkable=True)
        self.amplify.setAutoDefault(False)
        row.addWidget(self.scene)
        for name, control in (("Ruido", self.noise), ("Reservados", self.reserved)):
            row.addWidget(QLabel(name))
            row.addWidget(control)
            control.valueChanged.connect(self.calculate)
        row.addWidget(self.amplify)
        row.addStretch()
        self.scene.currentIndexChanged.connect(self._change_scene)
        self.amplify.toggled.connect(self._magnify)
        return panel

    @property
    def kind(self):
        return self.mode.currentData()

    def _change_mode(self):
        self.options.setCurrentIndex(self.mode.currentIndex())
        self.calculate()

    def _change_scene(self):
        # El ajuste necesita seis puntos, así que la reserva depende de la escena.
        with QSignalBlocker(self.reserved):
            self.reserved.setMaximum(point_count(self.scene.currentData()) - 6)
        self.calculate()

    def calculate(self):
        self.data = None
        self.view.clear()
        self.sample.clear()
        self.metrics.clear()
        self.sample.setVisible(self.kind == "fit")
        try:
            if self.kind == "model":
                self._model()
            else:
                self._calibration()
        except ValueError as error:
            self.metrics.setText("Sin resultado")
            self.sample.hide()
            self.status.setText(str(error))

    def _model(self):
        m = model_view(self.focal.value(), self.distance.value(), self.angle.value(),
                       self.baseline.value())
        self.data = m
        self.view.show_model((SENSOR.columns, SENSOR.rows), m.edges, m.principal)
        vanishing = "\n".join(
            f"Eje {name}    " + ("en el infinito" if p is None else f"({p[0]:.6g}, {p[1]:.6g})")
            for name, p in zip("XYZ", m.vanishing))
        self.metrics.setText(
            f"K en píxeles\n{_matrix(m.k)}\n\nP = K [I | 0]\n{_matrix(m.camera)}\n\n"
            f"Puntos de fuga del cubo\n{vanishing}\n\n"
            f"Centro del cubo · Z = {m.depth:.6g} mm\n"
            f"Disparidad d = fB/Z = {m.disparity:.6g} px")
        self.legend.setText("Rectángulo · sensor de 640 × 480. Turquesa · cubo de 1 m. "
                            "Cruz violeta · punto principal.")
        self.status.setText("Cambia la focal, la distancia o el giro y observa el tamaño y las fugas.")

    def _calibration(self):
        scene = self.scene.currentData()
        synthetic = scene != "notes"
        self.noise.setToolTip("Desviación gaussiana sobre los píxeles observados")
        d = calibrate(scene, self.noise.value(), self.reserved.value())
        self.data = d
        self.view.show_pairs(
            d.observed, d.predicted, d.reserved,
            sensor=(SENSOR.columns, SENSOR.rows) if synthetic else None,
            principal=(d.factors.k[0][2], d.factors.k[1][2]) if synthetic else None)
        self._magnify()
        reserve = "Sin reserva" if d.reserve_rmse is None else f"{d.reserve_rmse:.4g} px"
        self.metrics.setText(
            f"RMSE de ajuste    {d.fit.rmse:.4g} px\nRMSE de reserva    {reserve}\n\n"
            f"Centro C\n{_numbers(d.factors.center)}\n\nK\n{_matrix(d.factors.k)}\n\n"
            f"R\n{_matrix(d.factors.rotation)}\n\n"
            f"Puntos de ajuste detrás de la cámara    {d.fit.behind}")
        self.legend.setText("Círculo · observado (amarillo si está reservado). "
                            "Aspa roja · predicción de P. Haz clic en un círculo.")
        self.status.setText("P se estima solo con los puntos de ajuste.")
        self._select(0)

    def _magnify(self):
        self.view.magnify = 20 if self.amplify.isChecked() else 1
        self.view.update()

    def _select(self, index):
        d = self.data
        if self.kind != "fit" or d is None:
            return
        self.view.select(index)
        (x, y), (u, v) = d.observed[index], d.predicted[index]
        self.sample.setText(
            f"Punto {index + 1} · {'Reserva' if d.reserved[index] else 'Ajuste'}\n"
            f"Escena    ({_numbers(d.world[index])})\n"
            f"Observado    ({x:.6g}, {y:.6g})\nPredicho    ({u:.6g}, {v:.6g})\n"
            f"Error    {hypot(u - x, v - y):.4g} px")
