from PySide6.QtCore import QPointF,Qt
from PySide6.QtGui import QPainter,QColor,QPolygonF,QPen,QLinearGradient
from PySide6.QtWidgets import (QDialog,QHBoxLayout,QVBoxLayout,QFormLayout,
    QWidget,QLabel,QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QPushButton,
    QListWidget,QMessageBox)
import numpy as np
from .tools import Tool,SHAPES,library


class Profile(QWidget):
    tool = None

    def paintEvent(self,event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(),QColor("#101a25"))
        if self.tool:
            tool = self.tool
            r = tool.radius
            xs = np.linspace(-r,r,161)
            heights = tool.height(abs(xs))
            scale = min((self.width()-56)/(2*r),(self.height()-52)/(heights[0]+r*.75))
            cx,cy = self.width()/2,self.height()-26
            outline = [QPointF(cx-r*scale,14)]
            outline += [QPointF(cx+x*scale,cy-h*scale) for x,h in zip(xs,heights)]
            outline.append(QPointF(cx+r*scale,14))
            fill = QLinearGradient(cx-r*scale,0,cx+r*scale,0)
            for x,color in [(0,"#406078"),(.36,"#dae9fa"),(1,"#517085")]:
                fill.setColorAt(x,QColor(color))
            p.setBrush(fill)
            p.setPen(QPen(QColor("#55dfbf"),1.5))
            p.drawPolygon(QPolygonF(outline))
            p.setPen(QPen(QColor("#55dfbf"),1,Qt.DashLine))
            p.drawLine(10,int(cy),self.width()-10,int(cy))
            p.setPen(QColor("#deebfa"))
            p.drawText(10,self.height()-6,f"Ø {tool.diameter:g} mm")
        p.end()


class ToolEditor(QDialog):
    def __init__(self, parent, *, create=False):
        super().__init__(parent)
        self.setWindowTitle("Werkzeug erstellen" if create else "Werkzeuge bearbeiten")
        self.tools = parent.tools.copy()
        self.path = parent.tool_path
        outer = QVBoxLayout(self)
        layout = QHBoxLayout()
        outer.addLayout(layout)
        sidebar = QWidget(self)
        left = QVBoxLayout(sidebar)
        left.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(sidebar)
        sidebar.setHidden(create)
        self.items = QListWidget(sidebar)
        self.items.setMinimumWidth(280)
        left.addWidget(self.items)
        buttons = QHBoxLayout()
        left.addLayout(buttons)
        for label,slot in [("Werkzeug erstellen",self.add),("Kopieren",self.copy),("Entfernen",self.remove)]:
            button = QPushButton(label)
            button.clicked.connect(slot)
            buttons.addWidget(button)
        form = QFormLayout()
        layout.addLayout(form)
        self.number = QSpinBox()
        self.number.setRange(1,999)
        self.name = QLineEdit()
        self.name.setMaxLength(48)
        self.shape = QComboBox()
        self.shape.addItems(list(SHAPES.values()))
        form.addRow("Nummer",self.number)
        form.addRow("Name",self.name)
        form.addRow("Form",self.shape)
        def size(label,max_value,unit):
            field = QDoubleSpinBox()
            field.setDecimals(3)
            field.setRange(0,max_value)
            field.setSuffix(unit)
            form.addRow(label,field)
            return field
        self.diameter = size("Durchmesser",200," mm")
        self.corner = size("Eckenradius",100," mm")
        self.angle = size("Spitzenwinkel",179,"°")
        self.preview = Profile()
        self.preview.setFixedSize(330,170)
        form.addRow(self.preview)
        self.note = QLabel()
        outer.addWidget(self.note)
        actions = QHBoxLayout()
        outer.addLayout(actions)
        cancel = QPushButton("Abbrechen")
        cancel.clicked.connect(self.reject)
        actions.addWidget(cancel)
        actions.addStretch()
        self.save = QPushButton("Erstellen" if create else "Werkzeuge speichern", objectName="accent")
        self.save.clicked.connect(self.commit)
        self.save.setDefault(True)
        actions.addWidget(self.save)
        self.items.currentRowChanged.connect(self.select)
        self.loading = False
        for field in [self.number,self.diameter,self.corner,self.angle]:
            field.valueChanged.connect(self.edit)
        self.name.textChanged.connect(self.edit)
        self.shape.currentIndexChanged.connect(self.edit)
        self.rebuild(0)
        if create:
            self.add()
            self.name.selectAll()
            self.name.setFocus()

    def rebuild(self,index):
        self.items.clear()
        self.items.addItems([t.label for t in self.tools])
        self.items.setCurrentRow(index)

    def select(self,index):
        if index<0:
            return
        self.loading = True
        t = self.tools[index]
        self.number.setValue(t.number)
        self.name.setText(t.name)
        self.shape.setCurrentIndex(list(SHAPES).index(t.shape))
        self.diameter.setValue(t.diameter)
        self.corner.setValue(t.corner)
        self.angle.setValue(t.angle)
        self.loading = False
        self.edit()

    def edit(self):
        if self.loading:
            return
        index = self.items.currentRow()
        shape = list(SHAPES)[self.shape.currentIndex()]
        self.corner.setEnabled(shape=="bull")
        self.angle.setEnabled(shape=="vee")
        try:
            t = Tool(self.number.value(),self.name.text(),shape,self.diameter.value(),
                     self.corner.value(),self.angle.value())
            if any(other.number==t.number for i,other in enumerate(self.tools) if i!=index):
                raise ValueError("Diese T-Nummer ist bereits vergeben.")
            self.tools[index] = t
            self.items.item(index).setText(t.label)
            self.note.setText("Änderungen gelten für neue Berechnungen.")
            self.preview.tool = t
        except ValueError as exc:
            self.note.setText(str(exc))
            self.preview.tool = None
        self.save.setEnabled(self.preview.tool is not None)
        self.preview.update()

    def insert(self,template):
        used = {t.number for t in self.tools}
        number = next((i for i in range(1,1000) if i not in used),None)
        if number is None:
            self.note.setText("Alle T-Nummern belegt.")
            return
        self.tools.append(Tool(number,template.name,template.shape,template.diameter,
                               template.corner,template.angle))
        self.rebuild(len(self.tools)-1)

    def add(self):
        self.insert(Tool(1,"Neu","flat",6,1))

    def copy(self):
        self.insert(self.tools[self.items.currentRow()])

    def remove(self):
        if len(self.tools)==1:
            self.note.setText("Mindestens ein Werkzeug behalten.")
            return
        index = self.items.currentRow()
        self.tools.pop(index)
        self.rebuild(min(index,len(self.tools)-1))

    def commit(self):
        try:
            self.tools = library(self.path,self.tools)
        except (OSError,ValueError) as error:
            QMessageBox.warning(self,"Speichern fehlgeschlagen",str(error))
            return
        self.accept()
