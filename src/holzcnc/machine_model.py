"""Offline representation of axis travel and the work origin."""
from dataclasses import dataclass, field
from math import isfinite


@dataclass(frozen=True)
class MachineEnvelope:
    travel: tuple[float, float, float]
    work_origin: tuple[float, float, float] | None = None
    work_origins: dict[str, tuple[float, float, float]] = field(default_factory=dict, hash=False)
    active_origin: str | None = None

    def __post_init__(self):
        if not self._vector(self.travel) or any(v <= 0 for v in self.travel):
            raise ValueError('Drei positive Verfahrwege erforderlich.')
        if self.work_origin is not None and not self._vector(self.work_origin):
            raise ValueError('Ungültiger Werkstücknullpunkt.')
        if not isinstance(self.work_origins, dict) or any(
                not isinstance(name, str) or not name.strip() or not name.isprintable()
                or not self._vector(position) for name, position in self.work_origins.items()):
            raise ValueError('Ungültige Werkstücknullpunktliste.')
        origins = {name: tuple(position) for name, position in self.work_origins.items()}
        object.__setattr__(self, 'travel', tuple(self.travel))
        object.__setattr__(self, 'work_origins', origins)
        if self.active_origin is not None:
            if not isinstance(self.active_origin, str) or self.active_origin not in origins:
                raise ValueError('Der aktive Werkstücknullpunkt fehlt.')
            object.__setattr__(self, 'work_origin', origins[self.active_origin])
        elif self.work_origin is not None:
            object.__setattr__(self, 'work_origin', tuple(self.work_origin))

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

    def machine_coordinates(self, position):
        return tuple(value - lower for value, (lower, _) in zip(position, self.bounds))

    def findings(self, moves):
        points = [moves[0].start, *(move.end for move in moves)]
        title = 'Arbeitsraum im Projektmodell (mm)'
        if self.active_origin:
            title += f' · {self.active_origin}'
        rows = [title]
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


def segment_intersects_box(start, end, bounds):
    """Clip the programmed tip segment to an axis-aligned setup body."""
    lower, upper = 0., 1.
    for a, b, (minimum, maximum) in zip(start, end, bounds):
        step = b - a
        if not step:
            if not minimum <= a <= maximum:
                return False
            continue
        entry, exit_ = sorted(((minimum - a) / step, (maximum - a) / step))
        lower, upper = max(lower, entry), min(upper, exit_)
        if lower > upper:
            return False
    return True


def fixture_findings(moves, fixtures):
    rows = []
    for node in fixtures:
        x, y, top = node['offset']
        width, height, thickness = node['size']
        bounds = ((x, x + width), (y, y + height), (top - thickness, top))
        hit = next((move for move in moves if not move.dwell
                    and segment_intersects_box(move.start, move.end, bounds)), None)
        if hit:
            rows.append(f"{node['name']}: Werkzeugspitzenbahn berührt den Körper ab Zeile {hit.line}.")
    if fixtures:
        return '\n'.join(['Spannmittel im Projekt', *(rows or ['Werkzeugspitzenbahn ohne Überschneidung.']),
                          'Geprüft wird die Spitzenbahn im Modell. Halter und Werkzeugradius bleiben offen.'])
    return ''


def edit_travel(parent, travel):
    from PySide6.QtWidgets import QDialog, QDoubleSpinBox, QFormLayout
    from .element_job_dialog import buttons

    dialog = QDialog(parent)
    dialog.setWindowTitle('Verfahrwege im Projektmodell')
    form = QFormLayout(dialog)
    fields = []
    for axis, value in zip('XYZ', travel):
        field = QDoubleSpinBox()
        field.setDecimals(3)
        field.setRange(.001, 1000000)
        field.setValue(value)
        form.addRow(f'Verfahrweg {axis} (mm)', field)
        fields.append(field)
    buttons(dialog, form)
    if dialog.exec():
        return tuple(field.value() for field in fields)
    return None
