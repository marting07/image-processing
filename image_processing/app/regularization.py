"""Membrana resuelta por Gauss–Seidel, gradiente conjugado y Fourier."""

from PyQt6.QtWidgets import QPushButton

from image_processing.adapters import jobs
from image_processing.app.convergence import NAMES, IterativeDialog
from image_processing.app.edge_preserving import EdgePreservingDialog
from image_processing.app.incomplete import IncompleteDialog
from image_processing.app.signal_controls import choice, number


class RegularizationDialog(IterativeDialog):
    """Compara los métodos. La membrana se encadena desde 9E."""

    title = "Visión II · Regularización y métodos de solución"
    brand = "Regularización 15A"
    known_label = "Escena conocida"
    preparing = "Resolviendo con Fourier…"
    detecting = "Iterando con Gauss–Seidel y gradiente conjugado…"

    def _header(self):
        head = super()._header()
        self.incomplete = QPushButton("Datos incompletos 15B…")
        self.preserving = QPushButton("Bordes 15C…")
        for button, practice in ((self.incomplete, IncompleteDialog),
                                 (self.preserving, EdgePreservingDialog)):
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked, practice=practice: self._open_practice(practice))
            # Antes de los tres botones de zoom.
            head.insertWidget(head.count() - 3, button)
        return head

    def _controls(self):
        self.noise.setValue(20)
        self.weight = number("Peso λ de la suavidad", 0, 1000, 2, 0.5)
        self.border = choice("Borde", ((False, "Libre"), (True, "Periódico")))
        stopping = self._stopping((("zero", "Cero"), ("data", "Observación g")), 200)
        self.weight.valueChanged.connect(self.calculate)
        self.border.currentIndexChanged.connect(self.calculate)
        return (self._row((*self.input_fields, ("λ", self.weight), ("Borde", self.border),
                           *stopping)),)

    def _field_job(self):
        return jobs.regularization_field, (
            self.image, self.channel.currentData(), self.scene.currentData(), self.noise.value(),
            self.weight.value(), self.border.currentData(),
        )

    def _detection_job(self):
        return jobs.regularization_runs, (
            self.field, self.start.currentData(), self.tolerance.currentData(), self.limit.value(),
        )

    def _views(self):
        e, name = self.estimate, NAMES[self.method.currentData()]
        gap = f"Blanco = {e.peak:.2g} niveles" if e.peak else "Sin diferencia"
        return (("Observación g", self.field.plane), (f"Solución · {name}", e.image),
                (f"Distancia a Fourier · {gap}", e.gap_view),
                ("Error frente a la escena ×4" if self.known else "Cambio |f − g| ×4", e.change_view))

    def _show_result(self):
        estimates = self.data.estimates
        text = self._show_convergence()
        text += (f"\nEnergía   ·   En g {self.field.initial.total:.4g}   ·   "
                 f"Mínima {estimates['fourier'].energy.total:.4g}")
        if self.data.noisy is not None:
            text += (f"   ·   RMSE con ruido {self.data.noisy:.2f}   ·   "
                     f"Restaurado {estimates['fourier'].rmse:.2f}")
        self.summary.setText(text)
        self.status.setText("Pulsa un píxel para revisar su ecuación. Los tres métodos resuelven "
                            "(I + λL) f = g.")

    def _inspect(self, x, y):
        e, system = self.estimate, self.field.system
        i = y * self.field.plane.shape[1] + x
        near = system.near[i]
        around = sum(e.values[j] for j in near)
        self.point.setText(f"{NAMES[self.method.currentData()]}   ·   ({x}, {y})")
        text = (f"g {system.data[i]:.0f}   ·   f {e.values[i]:.4f}\n"
                f"{len(near)} vecinos con suma {around:.4f}\n"
                f"(g + λ · suma) / (1 + {len(near)}λ) = "
                f"{(system.data[i] + system.weight * around) / (1 + len(near) * system.weight):.4f}\n"
                f"Residuo del píxel {e.residual[i]:.2e}\n"
                f"Residuo relativo {e.history[-1]:.2e}\n"
                f"Energía {e.energy.total:.6g}\n"
                f"RMS a Fourier {e.gap:.2e} niveles")
        if e.rmse is not None:
            text += f"\nRMSE frente a la escena {e.rmse:.3f}"
        self.readout.setText(text)
