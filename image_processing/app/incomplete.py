"""Membrana con píxeles perdidos, resuelta por métodos iterativos."""

from image_processing.adapters import jobs
from image_processing.app.convergence import NAMES, IterativeDialog
from image_processing.app.signal_controls import choice, number


class IncompleteDialog(IterativeDialog):
    """La imagen completa se conserva solo para medir la reconstrucción."""

    title = "Visión II · Reconstrucción de datos incompletos"
    brand = "Datos incompletos 15B"
    known_label = "Escena conocida"
    preparing = "Quitando píxeles…"
    detecting = "Reconstruyendo con los métodos iterativos…"

    def _controls(self):
        self.kind = choice("Pérdida", (("random", "Al azar"), ("blocks", "Bloques")))
        self.fraction = number("Porcentaje de píxeles perdidos", 0, 95, 50, 5)
        self.fraction.setSuffix(" %")
        self.weight = number("Peso λ de la suavidad", 0.01, 1000, 0.5, 0.1)
        stopping = self._stopping((("mean", "Media de los datos"), ("zero", "Cero")), 300)
        self.kind.currentIndexChanged.connect(self.calculate)
        for spin in (self.fraction, self.weight):
            spin.valueChanged.connect(self.calculate)
        return (self._row((*self.input_fields, ("Pérdida", self.kind), ("Perdidos", self.fraction),
                           ("λ", self.weight))), self._row(stopping))

    def _field_job(self):
        return jobs.incomplete_field, (
            self.image, self.channel.currentData(), self.scene.currentData(), self.noise.value(),
            self.kind.currentData(), self.fraction.value() / 100, self.weight.value(),
        )

    def _detection_job(self):
        return jobs.incomplete_runs, (
            self.field, self.start.currentData(), self.tolerance.currentData(), self.limit.value(),
        )

    def _views(self):
        e, name = self.estimate, NAMES[self.method.currentData()]
        return (("Imagen completa" if not self.known else "Escena sin ruido", self.field.clean),
                ("Datos · Rosa si se perdió", self.field.observed_view),
                (f"Reconstrucción · {name}", e.image), ("Error ×4", e.error_view))

    def _show_result(self):
        d, total = self.data, len(self.field.system.data)
        text = self._show_convergence()
        text += f"\nPerdidos {self.field.lost} de {total}"
        if self.field.lost:
            text += f"   ·   RMSE en ellos   ·   Media de los datos {d.mean_error:.2f}"
            for name in ("conjugate", "fourier"):
                text += f"   ·   {NAMES[name]} {d.estimates[name].rmse_lost:.2f}"
        self.summary.setText(text)
        self.status.setText("Fourier no admite la máscara y toma los perdidos como ceros. "
                            "Se muestra para comparar.")

    def _inspect(self, x, y):
        e, system = self.estimate, self.field.system
        i = y * self.field.plane.shape[1] + x
        near, present = system.near[i], system.present[i]
        around = sum(e.values[j] for j in near)
        self.point.setText(f"{'Observado' if present else 'Perdido'}   ·   ({x}, {y})")
        if present:
            text = (f"g {system.data[i]:.0f}   ·   f {e.values[i]:.3f}\n"
                    f"(g + λ · suma) / (1 + {len(near)}λ) = "
                    f"{(system.data[i] + system.weight * around) / (1 + len(near) * system.weight):.3f}")
        else:
            text = (f"Sin dato   ·   f {e.values[i]:.3f}\n"
                    f"Media de sus {len(near)} vecinos {around / len(near):.3f}")
        text += (f"\nValor real {self.field.clean[y, x]}\n"
                 f"Residuo del píxel {e.residual[i]:.2e}\n"
                 f"Energía {e.energy.total:.5g}\n"
                 f"RMSE en los observados {e.rmse_kept:.2f}")
        if e.rmse_lost is not None:
            text += f"\nRMSE en los perdidos {e.rmse_lost:.2f}"
        self.readout.setText(text)
