"""Select stock-referenced model operations and their tools in machining order."""
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFormLayout,
                               QLabel, QLineEdit, QMessageBox, QTabWidget, QVBoxLayout, QWidget)

from .element_job_dialog import buttons
from .project import element_job, references
from .tools import from_source


OPERATIONS = (('rough', 'Schruppen'), ('outline', 'Konturschnitt'), ('finish', 'Relief schlichten'))


class ModelJobsDialog(QDialog):
    def __init__(self, parent, models, blank, tools, preferred=None, previous=None):
        super().__init__(parent)
        self.setWindowTitle('Modell aus Rohteil bearbeiten')
        self.blank = blank
        self.models = models
        self.jobs = []
        self.previous = previous
        self.fields = {}
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.model = QComboBox()
        for model in models:
            self.model.addItem(model['name'])
        selected = references(previous)[0] if previous else preferred
        self.model.setCurrentIndex(next((i for i, n in enumerate(models) if n['id'] == selected), 0))
        form.addRow('Fertigteil', self.model)
        form.addRow('Rohteil', QLabel(blank['name'] + '   ·   ' +
                                     ' × '.join(f'{v:g}' for v in blank['size']) + ' mm'))
        layout.addWidget(QLabel('Bearbeitung von +Z in der Größe und Lage des Modells.'))
        old = previous.parameters if previous else {}
        tabs = QTabWidget()
        layout.addWidget(tabs)
        for op, label in OPERATIONS:
            if previous and old['stock_operation'] != op:
                continue
            page = QWidget()
            tabs.addTab(page, label)
            panel = QFormLayout(page)
            enabled = QCheckBox('In den Jobplan übernehmen')
            enabled.setChecked(True)
            if not previous:
                panel.addRow(enabled)
            name = QLineEdit(previous.name) if previous else None
            if name:
                panel.addRow('Jobname', name)
            cutter = QComboBox()
            saved = from_source(previous.source) if previous else None
            choices = [t for t in tools if op != 'rough' or t.shape == 'flat']
            if saved and saved not in choices:
                choices.append(saved)
            for tool in choices:
                cutter.addItem(tool.label, tool)
            preferred_shape = 'ball' if op == 'finish' else 'flat'
            cutter.setCurrentIndex(next((i for i, t in enumerate(choices)
                                         if (t == saved if saved else t.shape == preferred_shape)), 0))
            panel.addRow('Werkzeug', cutter)
            values = {}
            def number(key, title, default, high, unit=' mm'):
                field = QDoubleSpinBox()
                field.setDecimals(3 if unit == ' mm' else 0)
                field.setRange(.001 if unit == ' mm' else 1, high)
                field.setValue(old.get(key, default))
                field.setSuffix(unit)
                panel.addRow(title, field)
                values[key] = field
            strategy = QComboBox()
            if op == 'rough':
                strategy.addItems(['Zickzack in X', 'Zickzack in Y', 'X/Y je Schicht wechseln'])
                strategy.setCurrentIndex(old.get('strategy', 0))
                panel.addRow('Rasterstrategie', strategy)
            if op != 'finish':
                number('step_z', 'Max. Z-Zustellung', 1, 200)
            if op != 'outline':
                number('step_xy', 'Max. XY-Bahnabstand', 1 if op == 'rough' else .5, 200)
            if op == 'finish':
                number('spacing', 'Punktabstand entlang X', .5, 100)
            number('clearance', 'Rückzug über Rohteil / Z0', 5, 1000)
            number('feed', 'Vorschub XY', 500, 50000, ' mm/min')
            number('plunge', 'Eintauchvorschub', 150, 50000, ' mm/min')
            number('rpm', 'Drehzahl', 10000, 100000, ' U/min')
            description = {
                'rough': 'Räumt jede erreichbare Schicht bis zur Unterkante des Fertigteils.',
                'outline': 'Schneidet die projizierte Außenkontur bis zur Unterseite des Rohteils.',
                'finish': 'Fährt die Oberseite mit 3D-Werkzeugkorrektur ab.',
            }
            panel.addRow(QLabel(description[op]))
            self.fields[op] = enabled, name, cutter, values, strategy
        buttons(self, layout)

    def accept(self):
        model = self.models[self.model.currentIndex()]
        jobs = []
        try:
            for op, label in OPERATIONS:
                if op not in self.fields:
                    continue
                enabled, name, cutter, values, strategy = self.fields[op]
                if not enabled.isChecked():
                    continue
                tool = cutter.currentData()
                if tool is None:
                    raise ValueError(f'{label} benötigt ein passendes Werkzeug.')
                settings = {key: field.value() for key, field in values.items()}
                settings.update(stock_operation=op, strategy=max(0, strategy.currentIndex()))
                settings.setdefault('step_xy', tool.radius)
                title = name.text().strip() if name else f"{model['name']} · {label}"
                jobs.append(element_job([model, self.blank], tool, settings, title))
            if not jobs:
                raise ValueError('Mindestens einen Bearbeitungsschritt auswählen.')
        except (ValueError, OverflowError) as error:
            QMessageBox.warning(self, 'Modellbearbeitung', str(error))
            return
        self.jobs = jobs
        super().accept()
