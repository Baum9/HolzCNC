from PySide6.QtWidgets import (QDialog,QFormLayout,QDoubleSpinBox,QComboBox,
    QLabel,QPushButton,QHBoxLayout,QVBoxLayout)
from .material import Stock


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
                          ("x","Linke Kante X"),("y","Untere Kante Y"),("top","Oberkante Z")]:
            field = QDoubleSpinBox()
            field.setRange(.01 if key in ("width","height","thickness") else -1e6,2e6)
            field.setDecimals(3)
            field.setSuffix(" mm")
            field.setValue(getattr(s,key))
            self.fields[key] = field
            form.addRow(label,field)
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

    def auto(self):
        rem = self.parent().view.removal
        margin = max((rem.tools.get(m.tool,self.fallback.currentData()).radius for m in self.parent().sim.moves),default=0)
        s = Stock.around(self.parent().sim.moves,max(5,margin+2))
        for key,field in self.fields.items():
            field.setValue(getattr(s,key))

    def stock(self):
        return Stock(**{k:f.value() for k,f in self.fields.items()},resolution=self.quality.currentData())
