"""Offline representation of axis travel and the work origin."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class MachineEnvelope:
    travel: tuple[float, float, float]
    work_origin: tuple[float, float, float] | None = None

    def __post_init__(self):
        if not self._vector(self.travel) or any(v <= 0 for v in self.travel):
            raise ValueError('Drei positive Verfahrwege erforderlich.')
        if self.work_origin is not None and not self._vector(self.work_origin):
            raise ValueError('Ungültiger Werkstücknullpunkt.')

    @staticmethod
    def _vector(value):
        return (isinstance(value, (tuple, list)) and len(value) == 3
                and all(type(v) in (int, float) and isfinite(v) for v in value))

    @property
    def verified(self):
        return False

    @classmethod
    def from_profile(cls, profile):
        travel = profile.get('vm', {}).get('axes', {}).get('travel_mm', [])
        return cls(tuple(travel))

    @property
    def bounds(self):
        origin = self.work_origin if self.work_origin is not None else (0., 0., self.travel[2])
        return tuple((-zero, length - zero) for zero, length in zip(origin, self.travel))

    def findings(self, moves):
        points = [moves[0].start, *(move.end for move in moves)]
        rows = ['Arbeitsraum im Projektmodell (mm)']
        for axis, (lower, upper), values in zip('XYZ', self.bounds, zip(*points)):
            shown = f'{axis} {min(values):.3f} bis {max(values):.3f}'
            if self.work_origin is None:
                excess = max(values) - min(values) - (upper - lower)
                result = f'Bahnspanne {excess:.3f} mm zu groß' if excess > 1e-8 else 'Werkstücknullpunkt offen'
            else:
                first = next((i for i, v in enumerate(values)
                              if v < lower - 1e-8 or v > upper + 1e-8), None)
                shown += f' / Modellgrenzen {lower:.3f} bis {upper:.3f}'
                result = ('innerhalb' if first is None else 'Start außerhalb' if first == 0
                          else f'außerhalb ab Zeile {moves[first - 1].line}')
            rows.append(f'{shown} · {result}')
        return '\n'.join(rows)


def edit_envelope(parent, envelope):
    from PySide6.QtWidgets import QCheckBox, QDialog, QDoubleSpinBox, QFormLayout
    from .element_job_dialog import buttons

    dialog = QDialog(parent)
    dialog.setWindowTitle('Maschinenarbeitsraum')
    form = QFormLayout(dialog)
    travel_fields = []
    origin_fields = []
    for axis, value in zip('XYZ', envelope.travel):
        field = QDoubleSpinBox()
        field.setDecimals(3)
        field.setRange(.001, 1000000)
        field.setValue(value)
        form.addRow(f'Verfahrweg {axis} (mm)', field)
        travel_fields.append(field)
    use_origin = QCheckBox('Werkstücknullpunkt für die Projektprüfung setzen')
    use_origin.setChecked(envelope.work_origin is not None)
    form.addRow(use_origin)
    for axis, value in zip('XYZ', envelope.work_origin or (0, 0, envelope.travel[2])):
        field = QDoubleSpinBox()
        field.setDecimals(3)
        field.setRange(-1000000, 1000000)
        field.setValue(value)
        field.setEnabled(use_origin.isChecked())
        use_origin.toggled.connect(field.setEnabled)
        form.addRow(f'Werkstücknullpunkt {axis} ab Maschinenminimum (mm)', field)
        origin_fields.append(field)
    buttons(dialog, form)
    if dialog.exec():
        origin = tuple(field.value() for field in origin_fields) if use_origin.isChecked() else None
        return MachineEnvelope(tuple(field.value() for field in travel_fields), origin)
    return None
