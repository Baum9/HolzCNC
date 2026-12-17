from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QIODevice, QSaveFile
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog,
                               QFormLayout, QLabel, QMessageBox, QSpinBox)

from .element_job_dialog import buttons
from .fixture_plate import Plate, plate_project
from .project import dump_project
from .tools import Tool


def save_plate(window):
    dialog = QDialog(window)
    dialog.setWindowTitle('Rastergrundplatte · Simulationsprojekt')
    form = QFormLayout(dialog)
    w, h, _ = window.profile['vm']['axes']['travel_mm']
    rail = window.profile['machine']['support_rail_z_mm']
    form.addRow(QLabel(f'Profilfläche {w:g} × {h:g} mm · Platte 12 mm · Oberseite absolut Z {rail+12:g} mm'))
    form.addRow(QLabel('Werkstücknullpunkt an der linken unteren Ecke auf der Plattenoberseite.'))
    cfg = Plate()
    values = {}
    def number(key, title, low, high, unit, integer=False):
        field = QSpinBox() if integer else QDoubleSpinBox()
        field.setRange(low, high)
        field.setValue(getattr(cfg, key))
        field.setSuffix(unit)
        form.addRow(title, field)
        values[key] = field
    number('grid_width', 'Gravierraster Breite, zentriert', 12, 1000000, ' mm', True)
    number('grid_height', 'Gravierraster Höhe, zentriert', 12, 1000000, ' mm', True)
    number('pitch', 'Gravurabstand X/Y', 12, 250, ' mm', True)
    number('hole_pitch', 'Bohrungsabstand X/Y', 1, 1000000, ' mm', True)
    form.addRow(QLabel('Randzahlen geben Millimeter ab der unteren linken Rasterecke an.'))
    number('margin', 'Mindestrand für Bohrungsmitten', 1., 150., ' mm')
    number('diameter', 'Bohrungsdurchmesser', .1, 50., ' mm')
    number('depth', 'Bohrtiefe ab Oberfläche', .1, 12., ' mm')
    number('lead', 'Zustellung je Helixumdrehung', .1, 12., ' mm')
    tools = list(window.tools)
    def selector(title, shape, diameter):
        choices = [t for t in tools if t.shape == shape and (shape != 'vee' or t.angle == 90)]
        if not any(t.diameter == diameter for t in choices):
            used = {t.number for t in tools}
            n = next((i for i in range(1, 1000) if i not in used), None)
            if n is not None:
                t = Tool(n, 'Plattenfräser' if shape == 'flat' else 'Gravur 90°', shape, diameter)
                tools.append(t)
                choices.append(t)
        combo = QComboBox()
        for t in choices:
            combo.addItem(t.label, t)
        combo.setCurrentIndex(next((i for i,t in enumerate(choices) if t.diameter == diameter), 0))
        form.addRow(title, combo)
        return combo
    mill = selector('Helixfräser', 'flat', 3.)
    vee = selector('90°-Gravur · Tiefe 1 mm', 'vee', 6.)
    number('feed', 'Helixvorschub', 1., 2000., ' mm/min')
    number('engrave_feed', 'Graviervorschub', 1., 2000., ' mm/min')
    number('plunge', 'Senkrechter Vorschub', 1., 1200., ' mm/min')
    number('rpm', 'Drehzahl im Simulationsprogramm', 4500, 27000, ' U/min', True)
    corner = QCheckBox('Vorbereitete rechteckige Aussparung oben links')
    form.addRow('Tasterfreiraum R20', corner)
    number('corner_x', 'Eckausschnitt Breite', 1., w, ' mm')
    number('corner_y', 'Eckausschnitt Höhe', 1., h, ' mm')
    for key in ('corner_x', 'corner_y'):
        values[key].setEnabled(False)
        corner.toggled.connect(values[key].setEnabled)
    buttons(dialog, form)
    while dialog.exec():
        try:
            if not mill.currentData() or not vee.currentData():
                raise ValueError('Passenden Fräser und 90°-Gravirstichel in der Werkzeugliste anlegen.')
            cfg = replace(cfg, corner=corner.isChecked(), **{k: f.value() for k, f in values.items()})
            nodes, jobs, setup, count = plate_project(window.profile, cfg, mill.currentData(), vee.currentData())
            path, _ = QFileDialog.getSaveFileName(window, f'Grundplatte mit {count} Bohrungen speichern',
                str(window.root / 'Rastergrundplatte.holzprojekt'), 'HolzCNC (*.holzprojekt)')
            if not path:
                continue
            if not path.lower().endswith('.holzprojekt'):
                path += '.holzprojekt'
            output = QSaveFile(path)
            raw = dump_project(nodes, jobs, setup).encode('utf-8')
            if not output.open(QIODevice.WriteOnly) or output.write(raw) != len(raw) or not output.commit():
                raise OSError(output.errorString())
            return Path(path)
        except (ValueError, OSError) as exc:
            QMessageBox.warning(dialog, 'Rastergrundplatte', str(exc))
