from pathlib import Path
from dataclasses import replace
from PySide6.QtCore import QSaveFile,QIODevice,Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
    QTreeWidget,QTreeWidgetItem,QHeaderView,QFileDialog,QInputDialog,QMessageBox)
from .jobs import Job,assemble,serialize,restore
from .tools import from_source
from .import_dialog import ImportDialog


class Planner(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle("HolzCNC   /   Jobplan")
        self.resize(820,500)
        self.jobs = parent.jobs.copy()
        self.tools = parent.tools
        self.root = parent.root
        lay = QVBoxLayout(self)
        lay.setSpacing(12)
        top = QHBoxLayout()
        lay.addLayout(top)
        top.addWidget(QLabel("Jobplan",objectName="brand"))
        top.addStretch()

        def button(row,text,slot):
            b = QPushButton(text)
            b.setAutoDefault(False)
            b.clicked.connect(slot)
            row.addWidget(b)
            return b

        button(top,"Neu",self.clear_plan)
        button(top,"Plan öffnen",self.open_plan)
        button(top,"Speichern …",self.save_plan)
        add = QHBoxLayout()
        lay.addLayout(add)
        button(add,"+ Bild",lambda:self.asset(False))
        button(add,"+ 3D-Relief",lambda:self.asset(True))
        button(add,"+ NC",self.nc)
        button(add,"+ Stopp",lambda:self.append(Job("Auf Weiter warten","stop")))
        button(add,"+ Zeitpause",lambda:self.wait())
        add.addStretch()
        self.items = QTreeWidget()
        self.items.setRootIsDecorated(False)
        self.items.setHeaderLabels(["Nr.","Job","Verfahren","Werkzeug","U/min","mm/min"])
        self.items.header().setStretchLastSection(False)
        self.items.header().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.items.header().setSectionResizeMode(1,QHeaderView.Stretch)
        self.items.setStyleSheet("""
            QTreeWidget {background:#101a25;border:none}
            QTreeWidget::item {padding:10px;border-bottom:1px solid #293e54}
            QTreeWidget::item:selected {background:#265568;color:white}
            QHeaderView::section {background:#293e54;color:#deebfa;padding:9px;border:none}
        """)
        self.items.itemDoubleClicked.connect(lambda _:self.edit())
        lay.addWidget(self.items)
        row = QHBoxLayout()
        lay.addLayout(row)
        button(row,"↑ Hoch",lambda:self.shift(-1))
        button(row,"↓ Runter",lambda:self.shift(1))
        button(row,"Bearbeiten",self.edit)
        button(row,"Kopieren",self.copy)
        button(row,"Entfernen",self.remove)
        row.addStretch()
        self.hint = QLabel()
        lay.addWidget(self.hint)
        bottom = QHBoxLayout()
        lay.addLayout(bottom)
        button(bottom,"Abbrechen",self.reject)
        bottom.addStretch()
        button(bottom,"Plan übernehmen",self.apply).setObjectName("accent")
        self.refresh(0)

    def refresh(self,index):
        self.items.clear()
        for n,j in enumerate(self.jobs,1):
            if j.kind in ("model","image"):
                tool = from_source(j.source)
                kind = "3D" if j.kind=="model" else "Kontur" if j.settings.get("mode")==0 else "Schraffur"
                fields = [kind,f"T{tool.number:02}",f"{j.settings['rpm']:g}",f"{j.settings['feed']:g}"]
            else:
                fields = [{"wait":f"{j.seconds:g} s","stop":"Stopp · M0","nc":"NC-Programm"}[j.kind],"–","–","–"]
            item = QTreeWidgetItem([f"{n:02}",j.name,*fields])
            item.setToolTip(1,j.path or j.name)
            self.items.addTopLevelItem(item)
        self.items.setCurrentItem(self.items.topLevelItem(min(index,len(self.jobs)-1)))
        self.hint.setText("Von oben nach unten · Doppelklick zum Bearbeiten · Übernehmen setzt die Simulation zurück."
                          if self.jobs else "Mit + Bild oder + 3D-Relief den ersten Job anlegen.")

    def clear_plan(self):
        self.jobs.clear()
        self.refresh(0)

    def nc(self):
        name,_ = QFileDialog.getOpenFileName(self,"NC als Job",str(self.root/"examples"),"NC (*.nc *.NC *.tap *.gcode)")
        if not name:
            return
        try:
            from .gcode import parse
            path = Path(name)
            raw = path.read_bytes()
            try:
                source = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                source = raw.decode("cp1252")
            parse(source)
            self.append(Job(path.stem,"nc",name,source))
        except (ValueError,OSError) as exc:
            QMessageBox.warning(self,"NC prüfen",str(exc))

    def append(self,job):
        self.jobs.append(job)
        self.refresh(len(self.jobs)-1)

    def shift(self,direction):
        i = self.items.indexOfTopLevelItem(self.items.currentItem())
        if i>=0 and 0<=i+direction<len(self.jobs):
            self.jobs.insert(i+direction,self.jobs.pop(i))
            self.refresh(i+direction)

    def remove(self):
        i = self.items.indexOfTopLevelItem(self.items.currentItem())
        if i>=0:
            self.jobs.pop(i)
            self.refresh(i)

    def copy(self):
        i = self.items.indexOfTopLevelItem(self.items.currentItem())
        if i>=0:
            self.append(replace(self.jobs[i],name=self.jobs[i].name+" Kopie"))

    def edit(self):
        i = self.items.indexOfTopLevelItem(self.items.currentItem())
        if i<0:
            return
        j = self.jobs[i]
        if j.kind=="wait":
            self.wait(i)
        elif j.kind in ("stop","nc"):
            name,ok = QInputDialog.getText(self,"Job","Hinweis für die Pause" if j.kind=="stop" else "Name",text=j.name)
            if ok and name.strip():
                self.jobs[i] = replace(j,name=name.strip())
                self.refresh(i)
        else:
            self.asset(j.kind=="model",i)

    def wait(self,i=None):
        value,ok = QInputDialog.getDouble(self,"Zeitpause","Sekunden",2 if i is None else self.jobs[i].seconds,
                                         .01,86400,2)
        if ok:
            job = Job("Zeitpause","wait",seconds=value)
            if i is None:
                self.append(job)
            else:
                self.jobs[i] = job
                self.refresh(i)

    def asset(self,model,i=None):
        old = None if i is None else self.jobs[i]
        path = Path(old.path) if old else None
        if path and not path.is_absolute():
            path = self.root/path
        if not path or not path.is_file():
            pattern = "3D (*.stl *.obj)" if model else "Bild (*.png *.jpg *.jpeg *.bmp *.webp)"
            name,_ = QFileDialog.getOpenFileName(self,"Vorlage wählen",str(self.root/"examples"),pattern)
            if not name:
                return
            path = Path(name)
        try:
            dialog = ImportDialog(self,path,model,old)
            if dialog.exec() and dialog.source:
                if i is None:
                    self.append(dialog.job())
                else:
                    self.jobs[i] = dialog.job()
                    self.refresh(i)
            dialog.deleteLater()
        except (OSError,ValueError,TypeError,OverflowError) as error:
            QMessageBox.warning(self,"Vorlage prüfen",str(error))

    def apply(self):
        try:
            self.source = assemble(self.jobs)
        except ValueError as e:
            QMessageBox.warning(self,"Jobplan prüfen",str(e))
            return
        self.accept()

    def save_plan(self):
        try:
            assemble(self.jobs)
            path,_ = QFileDialog.getSaveFileName(self,"Plan speichern",str(self.root/"Jobplan.holzcnc"),"HolzCNC (*.holzcnc)")
            if not path:
                return
            if Path(path).suffix.lower()!=".holzcnc":
                raise ValueError("Endung .holzcnc verwenden.")
            out = QSaveFile(path)
            raw = serialize(self.jobs).encode("utf8")
            if not out.open(QIODevice.WriteOnly) or out.write(raw)!=len(raw) or not out.commit():
                raise OSError(out.errorString())
            self.hint.setText("Gespeichert · "+Path(path).name)
        except (ValueError,OSError) as error:
            QMessageBox.warning(self,"Speichern fehlgeschlagen",str(error))

    def open_plan(self):
        path,_ = QFileDialog.getOpenFileName(self,"Plan öffnen",str(self.root),"HolzCNC (*.holzcnc)")
        if path:
            try:
                self.jobs = restore(Path(path).read_text(encoding="utf8"))
                self.refresh(0)
            except (ValueError,OSError,TypeError,OverflowError) as error:
                QMessageBox.warning(self,"Jobplan nicht geladen",str(error))
