"""Lectura de los dígitos manuscritos de UCI incluidos en el paquete."""

import gzip
from pathlib import Path


PATH = Path(__file__).resolve().parents[1] / "data" / "optdigits.csv.gz"
# Las primeras filas son de 30 personas y las últimas, de otras 13.
TRAINING, TOTAL = 3823, 5620


def read_digits():
    """Devuelve las filas de entrenamiento y las de prueba, como (64 niveles, dígito)."""
    rows = []
    with gzip.open(PATH, "rt", encoding="ascii") as file:
        for line in file:
            *values, kind = map(int, line.split(","))
            if len(values) != 64 or not 0 <= kind <= 9 or min(values) < 0 or max(values) > 16:
                raise ValueError("El archivo de dígitos está dañado.")
            rows.append((tuple(values), kind))
    if len(rows) != TOTAL:
        raise ValueError("El archivo de dígitos está incompleto.")
    return tuple(rows[:TRAINING]), tuple(rows[TRAINING:])
