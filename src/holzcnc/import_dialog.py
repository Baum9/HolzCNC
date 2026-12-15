from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QPixmap,QPainter,QPen,QPolygonF,QColor,QImage
from PySide6.QtWidgets import (QDialog,QFormLayout,QHBoxLayout,QVBoxLayout,
    QLabel,QPushButton,QDoubleSpinBox,QComboBox,QCheckBox,QSpinBox,QTabWidget)
from .cam import mesh, picture, read_image, relief
from .jobs import generate,contours,Job


class LiftMap(QLabel):
    """Display actual Z increments in the relief XY coordinate frame."""
    delta = None

    def __init__(self):
        super().__init__()
        self.setFixedSize(460,360)
        self.setMouseTracking(True)

    def set_map(self,stats,width,height):
        import numpy as np
        self.delta = stats["delta"]
        self.extent = width,height
        high = stats["max_lift"]
        self.maximum = high
        scale = min(428/width,262/height)
        w,h = max(1,round(width*scale)),max(1,round(height*scale))
        self.area = ((460-w)//2,(300-h)//2,w,h)
        u = np.nan_to_num(self.delta[::-1])/max(high,1e-8)
        colors = np.stack([np.interp(u,[0,.5,1],channel) for channel in
                          [(35,52,255),(59,208,186),(86,182,72)]],axis=2).astype(np.uint8)
        colors[~np.isfinite(self.delta[::-1])] = [16,26,37]
        img = QImage(colors.data,colors.shape[1],colors.shape[0],colors.strides[0],QImage.Format_RGB888)
        from PySide6.QtCore import QRect
        from PySide6.QtGui import QLinearGradient
        pix = QPixmap(self.size())
        pix.fill(QColor("#101a25"))
        p = QPainter(pix)
        p.drawImage(QRect(*self.area),img)
        bar = QLinearGradient(16,0,444,0)
        for t,color in [(0,"#233b56"),(.5,"#34d0b6"),(1,"#ffba48")]:
            bar.setColorAt(t,QColor(color))
        p.fillRect(16,297,428,7,bar)
        p.setPen(QColor("#deebfa"))
        p.drawText(16,324,"0 mm")
        p.drawText(315,324,f"Max. {high:.4f} mm")
        p.end()
        self.base = pix
        self.readout("Maus über die Karte bewegen")

    def readout(self,text):
        pix = self.base.copy()
        p = QPainter(pix)
        p.setPen(QColor("#55dfbf"))
        p.drawText(16,348,text)
        p.end()
        self.setPixmap(pix)

    def mouseMoveEvent(self,event):
        if self.delta is None:
            return
        from math import isfinite
        left,top,w,h = self.area
        pos = event.position()
        i = int((pos.x()-left)*self.delta.shape[1]//w)
        j = self.delta.shape[0]-1-int((pos.y()-top)*self.delta.shape[0]//h)
        if (0<=i<self.delta.shape[1] and 0<=j<self.delta.shape[0]
                and isfinite(self.delta[j,i])):
            x = i*self.extent[0]/(self.delta.shape[1]-1)
            y = j*self.extent[1]/(self.delta.shape[0]-1)
            self.readout(f"X {x:.2f}    Y {y:.2f}    ΔZ +{self.delta[j,i]:.4f} mm")
        else:
            self.readout("Außerhalb der Modellfläche")


class ImportDialog(QDialog):
    def __init__(self,parent,path,model,previous=None):
        self.ready = False
        self.path = path
        super().__init__(parent)
        self.model = model
        self.data = mesh(path) if model else read_image(path)
        self.setWindowTitle(("3D-Relief" if model else "Bildbahnen")+"   /   "+path.name)
        self.setMinimumWidth(810)
        layout = QVBoxLayout(self)
        body = QHBoxLayout()
        layout.addLayout(body)
        self.preview = QLabel()
        self.preview.setFixedSize(460,360)
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setStyleSheet("background:#101a25")
        if model:
            from .mesh_view import MeshView
            tabs = QTabWidget()
            tabs.setFixedWidth(464)
            self.mesh_view = MeshView(self.data)
            tabs.addTab(self.mesh_view,"3D-Modell")
            tabs.addTab(self.preview,"Werkzeugwege")
            self.lift = LiftMap()
            tabs.addTab(self.lift,"Z-Anhebung")
            self.tabs = tabs
            body.addWidget(tabs)
        else:
            body.addWidget(self.preview)
        from PySide6.QtWidgets import QWidget,QLineEdit
        controls = QVBoxLayout()
        body.addLayout(controls)
        self.job_name = QLineEdit(previous.name if previous else path.stem)
        self.job_name.setMaxLength(60)
        self.job_name.setPlaceholderText("Jobname")
        controls.addWidget(self.job_name)
        self.pages = QTabWidget()
        controls.addWidget(self.pages)
        basic,advanced = QWidget(),QWidget()
        self.pages.addTab(basic,"Geometrie")
        self.pages.addTab(advanced,"Bearbeitung")
        form = QFormLayout(basic)
        process = QFormLayout(advanced)
        process.setVerticalSpacing(5)
        self.mode = QComboBox()
        self.mode.addItems(["Von +Z","Von +X","Von +Y"] if model else ["Konturen","Schraffur"])
        form.addRow("Blickrichtung" if model else "Verfahren",self.mode)

        def number(label,default,maximum):
            field = QDoubleSpinBox()
            field.setRange(.01,maximum)
            field.setValue(default)
            field.setSuffix(" mm")
            field.setSingleStep(.1 if default<10 else 1)
            form.addRow(label,field)
            field.valueChanged.connect(self.invalidate)
            return field

        self.size_x = number("Breite",80,2000)
        self.depth = number("Reliefhöhe" if model else "Tiefe",5 if model else 1,100)
        self.spacing = number("Punktabstand X" if model else "Zeilenabstand",1,100)
        self.cutter = QComboBox()
        self.cutter.setMaximumWidth(236)
        for t in parent.tools:
            self.cutter.addItem(t.label,t)
        form.addRow("Werkzeug",self.cutter)
        if model:
            self.correct = QCheckBox("3D-Radiuskorrektur")
            self.correct.setChecked(True)
            self.correct.toggled.connect(self.invalidate)
            form.addRow(self.correct)
            self.cutter.setCurrentIndex(next((i for i,t in enumerate(parent.tools) if t.shape=="ball"),0))
        if not model:
            self.threshold = QSpinBox()
            self.threshold.setRange(0,255)
            self.threshold.setValue(128)
            self.threshold.valueChanged.connect(self.invalidate)
            form.addRow("Schwellwert", self.threshold)
            self.invert = QCheckBox("Helle Flächen auswählen")
            self.invert.toggled.connect(self.invalidate)
            form.addRow(self.invert)
        if model:
            self.mode.currentIndexChanged.connect(self.mesh_view.orient)
        self.cutter.currentIndexChanged.connect(self.invalidate)
        self.mode.currentIndexChanged.connect(self.invalidate)
        self.parameters = {}
        def add(key,label,default,unit,low,high):
            field = QDoubleSpinBox()
            field.setRange(low,high)
            field.setValue(default)
            field.setSuffix(unit)
            field.setDecimals(0 if unit in (" U/min"," mm/min") else 3)
            field.setSingleStep(100 if unit==" U/min" else 10 if unit==" mm/min" else .1)
            process.addRow(label,field)
            self.parameters[key] = field
            field.valueChanged.connect(self.invalidate)

        def choice(key,label,items):
            field = QComboBox()
            field.addItems(items)
            self.parameters[key] = field
            process.addRow(label,field)
            field.currentIndexChanged.connect(self.invalidate)
            return field

        add("rpm","Drehzahl",10000," U/min",1,100000)
        add("feed","Vorschub",500," mm/min",1,50000)
        add("plunge","Eintauchvorschub",150," mm/min",1,50000)
        self.entry = choice("entry","Eintauchen",["Senkrecht","Rampe auf Bahn","Stufen mit 0,2 s Pause"])
        add("length","Rampe / Stufe",3," mm",.01,1000)
        add("clearance","Rückzug über Z0",5," mm",.1,1000)
        for key in "xyz":
            add(key,"Versatz "+key.upper(),0," mm",-10000,10000)
        if model:
            add("stepover","Bahnabstand Y",1," mm",.01,100)
            choice("strategy","Zeilenfolge",["Zickzack","Einweg +X","Einweg −X"])
        else:
            choice("side","Bahn je Umriss",["Auf Kontur","Innen um Radius","Außen um Radius"])
            choice("direction","Umlauf",["Wie Vorlage","Im Uhrzeigersinn","Gegen Uhrzeigersinn"])
        self.parameters.update(width=self.size_x,depth=self.depth,spacing=self.spacing,mode=self.mode)
        if model:
            self.parameters["correct"] = self.correct
        else:
            self.parameters.update(threshold=self.threshold,invert=self.invert)
        if previous:
            from .tools import from_source
            old = from_source(previous.source)
            if old not in parent.tools:
                self.cutter.addItem(old.label+" (gespeichert)",old)
            self.cutter.setCurrentIndex(next(i for i in range(self.cutter.count()) if self.cutter.itemData(i)==old))
            for key,field in self.parameters.items():
                if key not in previous.settings:
                    continue
                value = previous.settings[key]
                if isinstance(field,QComboBox):
                    field.setCurrentIndex(value)
                elif isinstance(field,QCheckBox):
                    field.setChecked(value)
                else:
                    field.setValue(value)
        self.ready = True
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.note.setMaximumWidth(320)
        controls.addWidget(self.note)
        layout.addWidget(QLabel("Türkis · Bahn     Orange · Start und Richtung     Lokale Ansicht ohne XYZ-Versatz"))
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        cancel = QPushButton("Abbrechen")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        buttons.addStretch()
        build = QPushButton("Vorschau berechnen")
        build.clicked.connect(self.calculate)
        if model:
            build.clicked.connect(lambda: self.tabs.setCurrentIndex(1))
        buttons.addWidget(build)
        self.apply = QPushButton("Job übernehmen",objectName="accent")
        self.apply.setAutoDefault(False)
        self.apply.setObjectName("accent")
        self.apply.clicked.connect(self.accept)
        buttons.addWidget(self.apply)
        build.setDefault(True)
        self.invalidate()
        self.calculate()

    def job(self):
        return Job(self.job_name.text().strip() or self.path.stem,
                   "model" if self.model else "image",str(self.path),self.source,self.settings)

    def invalidate(self):
        if not self.ready:
            return
        self.parameters["length"].setEnabled(self.entry.currentIndex()!=0)
        if not self.model:
            for key in ("side","direction"):
                self.parameters[key].setEnabled(self.mode.currentIndex()==0)
        self.spacing.setEnabled(self.model or self.mode.currentIndex()==1)
        self.apply.setEnabled(False)
        self.source = None
        if self.model:
            self.tabs.setTabEnabled(2,False)
            self.lift.delta = None
            self.lift.clear()
        self.preview.setText("Vorschau neu berechnen")
        self.note.clear()

    def calculate(self):
        self.invalidate()
        width,depth,step = self.size_x.value(), self.depth.value(), self.spacing.value()
        mode = self.mode.currentIndex()
        tool = self.cutter.currentData()
        correct = self.model and self.correct.isChecked()
        stats = {}
        try:
            if self.model:
                paths,h,gray = relief(self.data,width,depth,step,mode,tool if correct else None,stats,self.parameters["stepover"].value())
            else:
                paths,h,gray = picture(self.data,width,depth,self.threshold.value(),
                                       self.invert.isChecked(),step,mode==1)
            self.settings = settings = {}
            for key,field in self.parameters.items():
                settings[key] = (field.currentIndex() if isinstance(field,QComboBox) else
                                 field.isChecked() if isinstance(field,QCheckBox) else field.value())
            if self.model and settings["strategy"]:
                for path in paths:
                    if (path[0][0]>path[-1][0]) == (settings["strategy"]==1):
                        path.reverse()
            elif not self.model and mode==0:
                paths = contours(paths,tool.radius,settings["side"],settings["direction"])
            self.source = generate(paths,tool,correct,settings)
        except (ValueError,OverflowError) as error:
            self.preview.setText("Keine Vorschau")
            self.note.setText(str(error))
            return
        description = "Ohne Radiuskorrektur"
        if not self.model and not mode and settings["side"]:
            description = self.parameters["side"].currentText()+f" · {tool.radius:g} mm"
        self.note.setText(f"{width:.2f} × {h:.2f} mm\n{len(paths)} Teilbahnen\n"+
                          (f"Max. Z-Anhebung {stats['max_lift']:.3f} mm\n{stats['changed']} Punkte korrigiert"
                           if correct else description))
        pad = tool.radius if not self.model and not mode and settings["side"]==2 else 0
        scale = min(436/(width+2*pad),336/(h+2*pad))
        pix = QPixmap(max(1,round((width+2*pad)*scale)),max(1,round((h+2*pad)*scale)))
        pix.fill(QColor('#101a25'))
        p = QPainter(pix)
        img = QImage(gray.data,gray.shape[1],gray.shape[0],gray.strides[0],QImage.Format_Grayscale8)
        margin = round(pad*scale)
        p.drawImage(pix.rect().adjusted(margin,margin,-margin,-margin),img)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#00c7aa"),1.4))
        for path in paths:
            p.drawPolyline(QPolygonF([QPointF((x+pad)*scale,(h-y+pad)*scale) for x,y,z in path]))
        from math import hypot
        p.setPen(QPen(QColor("#ff982d"),2))
        for path in paths[:24]:
            x,y,_ = path[0]
            start = QPointF((x+pad)*scale,(h-y+pad)*scale)
            p.drawEllipse(start,2,2)
            for x1,y1,_ in path[1:]:
                dx,dy = (x1-x)*scale,(y-y1)*scale
                length = hypot(dx,dy)
                if length>=9:
                    v = QPointF(dx/length,dy/length)
                    normal = QPointF(-v.y(),v.x())
                    end = start+v*9
                    p.drawLine(start,end)
                    for sign in (-1,1):
                        p.drawLine(end,end-v*4+normal*(sign*3))
                    break
        p.end()
        if correct:
            self.lift.set_map(stats,width,h)
            self.tabs.setTabEnabled(2,True)
        self.preview.setPixmap(pix)
        self.apply.setEnabled(True)
