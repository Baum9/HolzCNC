from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QDoubleSpinBox, QFormLayout, QLineEdit, QListWidget, QListWidgetItem, QVBoxLayout)

from .tools import from_source


def buttons(dialog, layout):
    controls = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    controls.accepted.connect(dialog.accept)
    controls.rejected.connect(dialog.reject)
    layout.addWidget(controls)
    return controls


def choose_elements(parent, elements, selected, title):
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    layout = QVBoxLayout(dialog)
    items = QListWidget()
    items.setSelectionMode(QAbstractItemView.ExtendedSelection)
    kinds = {'line': 'Linie', 'surface': 'Fläche', 'model': '3D', 'image': 'Bild'}
    for node in elements:
        item = QListWidgetItem(f"{node['name']}  ·  {kinds[node['kind']]}")
        item.setData(Qt.UserRole, node['id'])
        items.addItem(item)
        item.setSelected(node['id'] in selected)
    layout.addWidget(items)
    controls = buttons(dialog, layout)
    ok = controls.button(QDialogButtonBox.Ok)
    ok.setEnabled(bool(items.selectedItems()))
    items.itemSelectionChanged.connect(lambda: ok.setEnabled(bool(items.selectedItems())))
    if not dialog.exec():
        return []
    chosen = {item.data(Qt.UserRole) for item in items.selectedItems()}
    return [node for node in elements if node['id'] in chosen]


def contour_parameters(parent, tools, name, previous):
    dialog = QDialog(parent)
    dialog.setWindowTitle('Konturbearbeitung')
    form = QFormLayout(dialog)
    name_field = QLineEdit(name)
    form.addRow('Jobname', name_field)
    chooser = QComboBox()
    old_tool = from_source(previous.source) if previous else None
    for tool in [*tools, *([old_tool] if old_tool and old_tool not in tools else [])]:
        chooser.addItem(tool.label, tool)
    if old_tool:
        chooser.setCurrentIndex(chooser.findData(old_tool))
    form.addRow('Werkzeug', chooser)
    previous_settings = (previous.parameters or previous.settings) if previous else {}
    drawing = QCheckBox('Zeichnen auf der Oberfläche · Spindel aus')
    form.addRow(drawing)
    fields = {}
    for key, label, default, minimum, maximum in (
        ('depth', 'Tiefe (mm)', 1., .001, 1000.),
        ('clearance', 'Freihöhe über Z-Bezug (mm)', 5., .1, 1000.),
        ('feed', 'Vorschub (mm/min)', 450., 1., 50000.),
        ('plunge', 'Eintauchvorschub (mm/min)', 150., 1., 50000.),
        ('rpm', 'Drehzahl (U/min)', 10000., 1., 100000.),
    ):
        field = QDoubleSpinBox()
        field.setRange(minimum, maximum)
        field.setDecimals(3 if key in ('depth', 'clearance') else 0)
        value = previous_settings.get(key, default)
        if previous_settings.get('draw') and key in ('depth', 'rpm'):
            value = default
        field.setValue(value)
        fields[key] = field
        form.addRow(label, field)
    for key in ('depth', 'rpm'):
        drawing.toggled.connect(fields[key].setDisabled)
    drawing.setChecked(previous_settings.get('draw', False))
    buttons(dialog, form)
    if not dialog.exec():
        return None
    settings = {key: field.value() for key, field in fields.items()}
    if drawing.isChecked():
        settings.update(depth=0., rpm=0, draw=True)
    settings.update(x=0., y=0., z=0., mode=0, entry=0, length=1.)
    return name_field.text(), chooser.currentData(), settings
