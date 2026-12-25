"""Colores del laboratorio y estados de foco."""

STYLE = """
QWidget { color:#e4ebf5; font-size:13px; }
QMainWindow, QDialog, #base { background:#18202b; }
QLabel { background:transparent; }
#top { background:#1e2835; border-bottom:1px solid #303b49; }
#top QPushButton { padding:6px 7px; }
#brand { font-size:18px; font-weight:700; }
#heading { font-size:15px; font-weight:600; }
#value { font-size:14px; font-weight:500; }
#muted { color:#aebdd1; font-size:12px; }
#status { background:#111922; color:#b7c8db; padding:8px 16px; }
#note { background:#202f3d; color:#91e5d7; padding:10px; border-radius:6px; }
QPushButton, QSpinBox, QDoubleSpinBox, QComboBox {
  border:1px solid #39495c; background:#253140; border-radius:6px;
  padding:6px 10px; min-height:18px;
}
QComboBox QAbstractItemView { color:#18202b; background:white; }
QSlider::groove:horizontal { height:5px; background:#42546b; border-radius:2px; }
QSlider::sub-page:horizontal { background:#4cbaab; border-radius:2px; }
QSlider::handle:horizontal { background:#91f1dd; width:16px; margin:-6px 0; border-radius:8px; }
QSlider::handle:horizontal:disabled, QSlider::sub-page:horizontal:disabled { background:#586677; }
QPushButton:hover { background:#334257; }
QPushButton:checked { background:#164741; color:#91f1dd; border-color:#2f9988; }
QPushButton::menu-indicator { image:none; width:0; }
QMenu { background:#1b2735; color:#e4ebf5; border:1px solid #39495c; padding:4px; }
QMenu::item { padding:7px 26px 7px 14px; border-radius:4px; }
QMenu::item:selected { background:#334257; }
QPushButton#primary { background:#65e3cc; color:#102a29; font-weight:600; border-color:#65e3cc; }
QPushButton#primary:hover { background:#93f4e2; }
QPushButton:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled { color:#758399; }
QPushButton:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border-color:#75e2d3; }
"""
