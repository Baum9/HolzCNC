"""Persistent machine positions for work offsets and the fixture plate."""
import json
from pathlib import Path

from .machine_model import MachineEnvelope


CODES = tuple(f'G{number}' for number in range(54, 60))
LEGACY = 'project'
BASE_PLATE = 'Grundplatte'
BASE_PLATE_THICKNESS = 12.


def valid_offset(code, position):
    return (MachineEnvelope._vector(position)
            and (code in CODES or (code == BASE_PLATE and tuple(position[:2]) == (0., 0.))))


def coordinates(position):
    return '  '.join(f'{axis}{value:.3f}'.rstrip('0').rstrip('.')
                     for axis, value in zip('XYZ', position))


def settings_directory():
    from PySide6.QtCore import QStandardPaths

    location = QStandardPaths.writableLocation(QStandardPaths.GenericDataLocation)
    return (Path(location) if location else Path.home()) / 'HolzCNC'


def load_offsets(path, previous_path=None):
    try:
        data = json.loads(path.read_text(encoding='utf-8-sig'))
    except FileNotFoundError:
        return load_offsets(previous_path) if previous_path is not None else {}
    if not isinstance(data, dict) or any(
            not valid_offset(code, position)
            for code, position in data.items()):
        raise ValueError('Ungültige Koordinaten für G54–G59 oder die Grundplatte in der Nullpunktdatei.')
    return {code: tuple(position) for code, position in data.items()}


def store_offset(path, code, position, previous_path=None, *, create=False):
    from PySide6.QtCore import QIODevice, QLockFile, QSaveFile

    if (code not in (*CODES, BASE_PLATE)
            or (position is not None and not valid_offset(code, position))):
        raise ValueError('Ungültiger Werkstücknullpunkt.')
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(path) + '.lock')
    if not lock.tryLock(0):
        if lock.error() == QLockFile.LockError.LockFailedError:
            raise OSError('Die Nullpunktdatei wird gerade bearbeitet.')
        raise OSError(f'Die Nullpunktdatei konnte nicht zum Schreiben gesperrt werden: {path}')
    try:
        offsets = load_offsets(path, previous_path)
        if create and code in offsets:
            raise ValueError(f'{code} ist bereits belegt. Den Dialog erneut öffnen.')
        if position is None:
            offsets.pop(code, None)
        else:
            offsets[code] = position
        raw = json.dumps(offsets, indent=2, sort_keys=True, allow_nan=False).encode('utf-8')
        output = QSaveFile(str(path))
        if not output.open(QIODevice.WriteOnly) or output.write(raw) != len(raw) or not output.commit():
            raise OSError(output.errorString())
        return offsets
    finally:
        lock.unlock()


def edit_base_plate_z(parent, z):
    from PySide6.QtWidgets import QDialog, QDoubleSpinBox, QFormLayout, QLabel
    from .element_job_dialog import buttons

    dialog = QDialog(parent)
    dialog.setWindowTitle('Grundplatten-Nullpunkt bearbeiten')
    form = QFormLayout(dialog)
    form.addRow(QLabel('Grundplattenoberseite bei X0 / Y0'))
    field = QDoubleSpinBox()
    field.setDecimals(3)
    field.setRange(-1e6, 1e6)
    field.setSuffix(' mm')
    field.setValue(z)
    form.addRow('Z ab Maschinenminimum', field)
    buttons(dialog, form)
    return field.value() if dialog.exec() else None


def edit_offset(parent, offsets, active, save, *, create=False, stock_top=None):
    from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
                                   QFormLayout, QLabel, QMessageBox, QPushButton)
    from .element_job_dialog import buttons

    slots = [code for code in CODES if (code not in offsets) == create]
    if not slots:
        QMessageBox.information(parent, 'Werkstücknullpunkte',
                                'Alle Plätze G54 bis G59 sind belegt.' if create
                                else 'Zuerst einen Nullpunkt erstellen.')
        return
    dialog = QDialog(parent)
    dialog.setWindowTitle('Nullpunkt erstellen' if create else 'Nullpunkt bearbeiten')
    form = QFormLayout(dialog)
    slot = QComboBox()
    slot.addItems(slots)
    slot.setCurrentIndex(max(0, slot.findText(active or '')))
    form.addRow('Nullpunkt', slot)
    form.addRow(QLabel('Absolute Maschinenkoordinaten (mm)'))
    fields = []
    for axis in 'XYZ':
        field = QDoubleSpinBox()
        field.setDecimals(3)
        field.setRange(-1e6, 1e6)
        form.addRow(axis, field)
        fields.append(field)
    if stock_top is not None:
        use_surface = QPushButton(f'Rohteiloberfläche übernehmen (Z{stock_top:g} mm)')
        use_surface.clicked.connect(lambda: fields[2].setValue(stock_top))
        form.addRow(use_surface)
    clear = QPushButton('Gespeicherten Nullpunkt entfernen')
    if not create:
        form.addRow(clear)
    else:
        clear.hide()

    def update():
        position = offsets.get(slot.currentText())
        clear.setEnabled(position is not None)
        for field, value in zip(fields, position or (0., 0., 0.)):
            field.setValue(value)

    def persist(position):
        try:
            save(slot.currentText(), position)
        except (ValueError, OSError) as error:
            QMessageBox.warning(dialog, 'Nullpunkt nicht gespeichert', str(error))
            return False
        return True

    def remove():
        code = slot.currentText()
        if (QMessageBox.question(dialog, 'Nullpunkt entfernen',
                                 f'{code} aus der gemeinsamen Nullpunktliste entfernen?') == QMessageBox.Yes
                and persist(None)):
            dialog.reject()

    slot.currentIndexChanged.connect(update)
    clear.clicked.connect(remove)
    update()
    controls = buttons(dialog, form)
    controls.button(QDialogButtonBox.Ok).setText('Erstellen' if create else 'Speichern')
    while dialog.exec():
        if persist(tuple(field.value() for field in fields)):
            return
