from pathlib import Path
from dataclasses import replace
from PySide6.QtCore import QSaveFile,QIODevice,Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
    QTreeWidget,QTreeWidgetItem,QHeaderView,QFileDialog,QInputDialog,QMessageBox,QMenu,QToolButton)
from .jobs import Job,assemble,serialize,restore
from .tools import from_source
from .import_dialog import ImportDialog


class Planner(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle("HolzCNC   /   Jobplan")
        self.resize(820,500)
        self.jobs = parent.jobs.copy()
        self.nodes = parent.organizer.nodes.copy()
        preferred = parent.selected_machine_tool
        self.tools = sorted(parent.tools, key=lambda tool: tool != preferred)
        self.root = parent.root
        lay = QVBoxLayout(self)
        lay.setSpacing(12)
        top = QHBoxLayout()
        lay.addLayout(top)
        top.addWidget(QLabel("Fr\u00e4sjobs",objectName="brand"))
        top.addStretch()

        def button(row,text,slot):
            b = QPushButton(text)
            b.setAutoDefault(False)
            b.clicked.connect(slot)
            row.addWidget(b)
            return b

        def actions(row, title, entries):
            control = QToolButton()
            control.setText(title)
            control.setPopupMode(QToolButton.InstantPopup)
            menu = QMenu(control)
            for name, action in entries:
                menu.addAction(name, action)
            control.setMenu(menu)
            row.addWidget(control)

        actions(top, "Jobplan", [("Neuer Plan", self.clear_plan),
                                  ("Alten Plan \u00f6ffnen \u2026", self.open_plan),
                                  ("Als alten Plan speichern \u2026", self.save_plan)])
        add = QHBoxLayout()
        lay.addLayout(add)
        button(add, "+ Fr\u00e4sjob", lambda: self.element_job()).setObjectName("accent")
        button(add, "Modell aus Rohteil …", lambda: self.model_jobs())
        actions(add, "Weitere Schritte", [("NC-Datei \u2026", self.nc),
                ("Programmstopp", lambda: self.append(Job("Auf Weiter warten", "stop"))),
                ("Zeitpause \u2026", lambda: self.wait())])
        add.addStretch()
        self.items = QTreeWidget()
        self.items.setRootIsDecorated(False)
        self.items.setHeaderLabels(["Nr.","Job","Verfahren / Status","Werkzeug","U/min","mm/min","Elemente"])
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
        button(bottom,"\u00dcbernehmen und zur Simulation",self.apply).setObjectName("accent")
        self.refresh(0)

    def refresh(self,index):
        self.items.clear()
        from .organizer import children
        from .project import references, job_state
        names = {node['id']: node['name'] for node in children(self.nodes)}
        for n,j in enumerate(self.jobs,1):
            if j.kind in ("model","image","element"):
                tool = from_source(j.source)
                if j.kind=='element':
                    state = job_state(j, self.nodes)
                    kind = {'ready': 'Berechnet', 'stale': 'Neu berechnen',
                            'missing': 'Element fehlt', 'legacy': 'Ohne Referenz'}[state]
                else:
                    kind = "3D" if j.kind=="model" else "Kontur" if j.settings.get("mode")==0 else "Schraffur"
                fields = [kind,f"T{tool.number:02}",f"{j.settings['rpm']:g}",f"{j.settings['feed']:g}"]
            else:
                fields = [{"wait":f"{j.seconds:g} s","stop":"Stopp · M0","nc":"NC-Programm","plate":"Grundplatte"}[j.kind],"–","–","–"]
            item = QTreeWidgetItem([f"{n:02}",j.name,*fields,", ".join(names.get(key, "Fehlt") for key in references(j))])
            item.setToolTip(1,j.path or j.name)
            self.items.addTopLevelItem(item)
        self.items.setCurrentItem(self.items.topLevelItem(min(index,len(self.jobs)-1)))
        self.hint.setText(
            "Jobs werden in der gezeigten Reihenfolge simuliert. Doppelklick bearbeitet einen Job."
            if self.jobs else
            "Mit + Fr\u00e4sjob Geometrie ausw\u00e4hlen und Werkzeug, Tiefe und Vorschub einstellen.")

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
        elif j.kind in ("stop","nc","plate"):
            name,ok = QInputDialog.getText(self,"Job","Hinweis für die Pause" if j.kind=="stop" else "Name",text=j.name)
            if ok and name.strip():
                self.jobs[i] = replace(j,name=name.strip())
                self.refresh(i)
        elif j.kind=="element":
            self.element_job(i)
        else:
            self.asset(j.kind=="model",i)

    def model_jobs(self, index=None, preferred=None):
        from .model_jobs_dialog import ModelJobsDialog
        from .organizer import children
        models = [n for n in children(self.nodes) if n['kind'] == 'model']
        blank = next((n for n in children(self.nodes) if n['kind'] == 'stock'), None)
        if not models or blank is None:
            QMessageBox.information(self, "Modellbearbeitung",
                                    "Unter Elemente ein Modell laden und im Menü Rohteil "
                                    "„Rohteil mit Aufmaß um Modell“ wählen.")
            return False
        previous = self.jobs[index] if index is not None else None
        dialog = ModelJobsDialog(self, models, blank, self.tools, preferred, previous)
        if not dialog.exec():
            return False
        if index is None:
            index = len(self.jobs)
            self.jobs.extend(dialog.jobs)
        else:
            self.jobs[index] = dialog.jobs[0]
        self.refresh(index)
        return True

    def element_job(self, i=None, *, picked=None):
        from .element_job_dialog import choose_elements, contour_parameters
        from .organizer import children
        from .project import asset_data, element_job, references
        if i is not None and (self.jobs[i].parameters or {}).get('stock_operation'):
            return self.model_jobs(i)
        elements = [node for node in children(self.nodes)
                    if node['kind'] in ('line', 'surface', 'image', 'model')]
        if not elements:
            QMessageBox.information(self, 'Elementjob', 'Zuerst Geometrie im Arbeitsraum laden oder erstellen.')
            return
        old = self.jobs[i] if i is not None else None
        chosen = picked or choose_elements(self, elements, references(old) if old else [], 'Elemente f\u00fcr den Fr\u00e4sjob')
        if not chosen:
            return
        name = old.name if old else chosen[0]['name']
        kinds = {node['kind'] for node in chosen}
        try:
            if kinds <= {'line', 'surface'}:
                result = contour_parameters(self, self.tools, name, old)
                if result is None:
                    return
                name, tool, settings = result
            elif kinds in ({'image'}, {'model'}):
                model = 'model' in kinds
                previous = replace(old, settings=old.parameters or old.settings) if old else None
                node = chosen[0]
                dialog = ImportDialog(self, Path(name), model, previous, data=asset_data(node))
                if not model:
                    dialog.size_x.setEnabled(False)
                dialog.size_x.setToolTip('Breite der berechneten Bearbeitung je Element')
                if not previous or not model:
                    width = max(p[0] for p in node['points']) - min(p[0] for p in node['points'])
                    if width > 0:
                        dialog.size_x.setValue(width)
                        dialog.calculate()
                if not dialog.exec() or not dialog.source:
                    return
                name, tool, settings = dialog.job().name, dialog.cutter.currentData(), dialog.settings
            else:
                raise ValueError('Bilder, 3D-Modelle und Konturen bitte in getrennten Jobs bearbeiten.')
            job = element_job(chosen, tool, settings, name)
            if i is None:
                self.append(job)
            else:
                self.jobs[i] = job
                self.refresh(i)
            return True
        except (ValueError, OverflowError) as error:
            QMessageBox.warning(self, 'Elementjob', str(error))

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
            from .project import job_state, rebuild_element_job
            jobs = self.jobs.copy()
            for index, job in enumerate(jobs):
                if job_state(job, self.nodes) in ('stale', 'missing'):
                    jobs[index] = rebuild_element_job(job, self.nodes)
            self.source = assemble(jobs)
            self.jobs = jobs
        except ValueError as e:
            QMessageBox.warning(self,"Jobplan prüfen",str(e))
            return
        self.accept()

    def save_plan(self):
        try:
            if any(j.element_id for j in self.jobs):
                raise ValueError('Elementjobs bitte ?ber Projekt speichern sichern; der alte Jobplan enth?lt keine Elemente.')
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
                from .project import migrate_jobs
                jobs = restore(Path(path).read_text(encoding="utf-8-sig"))
                nodes = self.parent().organizer.nodes.copy()
                self.jobs, missing = migrate_jobs(jobs, self.root, nodes, Path(path).parent)
                self.nodes = nodes
                if missing:
                    QMessageBox.information(self, 'Jobplan geladen', 'Quelle fehlt oder ist unlesbar. '
                                            'Gespeicherte Bahnen bleiben erhalten: ' + ', '.join(missing))
                self.refresh(0)
            except (ValueError,OSError,TypeError,OverflowError) as error:
                QMessageBox.warning(self,"Jobplan nicht geladen",str(error))
