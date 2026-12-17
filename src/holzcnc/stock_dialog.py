from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QDoubleSpinBox, QFormLayout, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget)
from .material import Stock


class StockReferencePicker(QWidget):
    reference_selected = Signal()

    def __init__(self, reference_xy):
        super().__init__()
        self.setFixedSize(220, 124)
        rectangle = QFrame(self)
        rectangle.setGeometry(12, 12, 197, 101)
        rectangle.setStyleSheet('background: #25384a; border: 1px solid #879fb6; border-radius: 0;')
        self.points = QButtonGroup(self)
        names = (
            ('Unten links', 'Unten Mitte', 'Unten rechts'),
            ('Links Mitte', 'Mitte', 'Rechts Mitte'),
            ('Oben links', 'Oben Mitte', 'Oben rechts'),
        )
        for y, row in enumerate(names):
            for x, name in enumerate(row):
                button = QPushButton(self)
                button.setAccessibleName(name)
                button.setToolTip(name)
                button.setCheckable(True)
                button.setAutoDefault(False)
                button.setCursor(Qt.PointingHandCursor)
                button.setFixedSize(24, 24)
                button.move(98 * x, 50 * (2 - y))
                button.setStyleSheet("""
                    QPushButton {background: #293e54; border: 2px solid #b1c6da;
                                 border-radius: 12px; padding: 0}
                    QPushButton:hover, QPushButton:focus {border-color: white}
                    QPushButton:checked {background: #55dfbf; border-color: #e0fff8}
                """)
                self.points.addButton(button, 3 * y + x)
                if (x, y) == reference_xy:
                    button.setChecked(True)
        self.points.idClicked.connect(lambda _index: self.reference_selected.emit())

    def reference_xy(self):
        y, x = divmod(self.points.checkedId(), 3)
        return x, y


class ElementStockDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        organizer = parent.organizer
        node = organizer.stock_node()
        stock = parent.view.removal.stock
        self.setWindowTitle('Rohteil bearbeiten' if node else 'Rohteil erstellen')
        self.on_base_plate = organizer.base_plate is not None
        self.on_rails = (not self.on_base_plate and organizer.support_rail_z is not None
                         and (node is None or node.get('on_rails', False)))
        self.initial_stock = stock

        reference_xy = tuple(node.get('reference_xy', (0, 0))) if node else (0, 0)
        self.anchor_xy = (stock.x + reference_xy[0] * stock.width / 2,
                          stock.y + reference_xy[1] * stock.height / 2) if node else (0., 0.)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.dimensions = []
        for label, value in (('Breite X', stock.width), ('Länge Y', stock.height),
                             ('Dicke Z', stock.thickness)):
            field = QDoubleSpinBox()
            field.setDecimals(3)
            field.setRange(.001, 2e6)
            field.setSuffix(' mm')
            field.setValue(value)
            form.addRow(label, field)
            self.dimensions.append(field)

        if self.on_base_plate:
            form.addRow(QLabel('Unterseite auf der Grundplatte (Z0)'))
        instruction = QLabel('Bezugspunkt anklicken, um ihn auf X/Y = 0 zu setzen.')
        layout.addWidget(instruction)
        self.picker = StockReferencePicker(reference_xy)
        layout.addWidget(self.picker, 0, Qt.AlignHCenter)
        self.picker.reference_selected.connect(self.place_at_origin)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText('Übernehmen' if node else 'Erstellen')
        buttons.button(QDialogButtonBox.Cancel).setText('Abbrechen')
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def place_at_origin(self):
        self.anchor_xy = (0., 0.)

    def stock(self):
        width, height, thickness = (field.value() for field in self.dimensions)
        ref_x, ref_y = self.picker.reference_xy()
        x = self.anchor_xy[0] - ref_x * width / 2
        y = self.anchor_xy[1] - ref_y * height / 2
        top = self.initial_stock.top
        if self.on_base_plate:
            top = thickness
        elif self.on_rails:
            organizer = self.parent().organizer
            top = organizer.support_rail_z + thickness + organizer.envelope.bounds[2][0]
        return Stock(x, y, width, height, thickness, top, self.initial_stock.resolution)


class StockDialog(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle("Materialabtrag   /   Rohteil")
        rem = parent.view.removal
        s = rem.stock
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.fields = {}
        for key,label in [("width","Breite X"),("height","Länge Y"),("thickness","Dicke"),
                          ("x","Linke Kante X"),("y","Untere Kante Y"),("top","Oberkante im Projekt Z")]:
            field = QDoubleSpinBox()
            field.setRange(.01 if key in ("width","height","thickness") else -1e6,2e6)
            field.setDecimals(3)
            field.setSuffix(" mm")
            field.setValue(getattr(s,key))
            self.fields[key] = field
            form.addRow(label,field)
        self.on_base_plate = parent.organizer.base_plate is not None
        self.rail_z = parent.support_rail_z
        self.on_rails = QCheckBox('Rohteil liegt auf den Spannschienen')
        self.rail_height = QLabel()
        if self.on_base_plate:
            form.addRow(QLabel('Unterseite auf der Grundplatte (Z0)'))
            self.fields["top"].setReadOnly(True)
            self.fields["thickness"].valueChanged.connect(self.fields["top"].setValue)
            self.fields["top"].setValue(self.fields["thickness"].value())
        elif self.rail_z is not None:
            node = parent.organizer.stock_node()
            self.on_rails.setChecked(node is None or node.get('on_rails', False))
            form.addRow(self.on_rails)
            form.addRow(self.rail_height)
            self.on_rails.toggled.connect(self.update_rail_height)
            self.fields["thickness"].valueChanged.connect(self.update_rail_height)
            self.update_rail_height()
        self.quality = QComboBox()
        for value in (192,384,768):
            self.quality.addItem(f"{value} Zellen · längste Seite",value)
        self.quality.setCurrentIndex(self.quality.findData(s.resolution))
        form.addRow("Auflösung",self.quality)
        self.fallback = QComboBox()
        for t in parent.tools:
            self.fallback.addItem(t.label,t)
        self.fallback.setCurrentIndex(next((i for i,t in enumerate(parent.tools) if t==rem.fallback),0))
        form.addRow("Ersatzwerkzeug",self.fallback)
        missing = {m.tool for m in parent.sim.moves if not m.rapid and not m.dwell and m.tool not in rem.tools}
        names = ", ".join(sorted("ohne T" if n is None else f"T{n}" for n in missing))
        layout.addWidget(QLabel("Ersatz für "+names[:60] if names else "Alle Werkzeugnummern sind zugeordnet."))
        layout.addWidget(QLabel("Vorschub gilt als Schnitt, auch ohne M3. Eilgang bleibt unberücksichtigt."))
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        cancel = QPushButton("Abbrechen")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        auto = QPushButton("An Bahn anpassen")
        auto.clicked.connect(self.auto)
        buttons.addWidget(auto)
        auto.setEnabled(bool(parent.sim.moves))
        apply = QPushButton("Übernehmen",objectName="accent")
        apply.clicked.connect(self.accept)
        buttons.addWidget(apply)

    def update_rail_height(self):
        on_rails = self.on_rails.isChecked()
        self.rail_height.setVisible(on_rails)
        self.fields["top"].setReadOnly(on_rails)
        if on_rails:
            thickness = self.fields["thickness"].value()
            top = self.rail_z + thickness
            self.fields["top"].setValue(top + self.parent().organizer.envelope.bounds[2][0])
            self.rail_height.setText(
                f'Absolut Z{self.rail_z:g} + {thickness:g} = Z{top:g} mm')

    def auto(self):
        rem = self.parent().view.removal
        margin = max((rem.tools.get(m.tool,self.fallback.currentData()).radius for m in self.parent().sim.moves),default=0)
        s = Stock.around(self.parent().sim.moves,max(5,margin+2))
        for key,field in self.fields.items():
            if key != "top" or not (self.on_base_plate or self.on_rails.isChecked()):
                field.setValue(getattr(s,key))

    def stock(self):
        return Stock(**{k:f.value() for k,f in self.fields.items()},resolution=self.quality.currentData())
