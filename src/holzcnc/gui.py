import tomllib
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QElapsedTimer
from PySide6.QtWidgets import QWidget,QFileDialog,QMessageBox,QListWidgetItem
from .drivers import SimulatorDriver
from .gcode import parse
from .workspaces import build
from .material import Removal, Stock
from .stock_dialog import StockDialog
from .report import program_report, machine_info
from .tools import library,from_source,DEFAULTS,SHAPES


class Window(QWidget):
    def __init__(self, root):
        super().__init__()
        self.root = root
        self.jobs = []
        self.tool_path = root/"profiles/tools.json"
        try:
            self.tools = library(self.tool_path)
        except (OSError,ValueError) as error:
            self.tools = list(DEFAULTS)
            QMessageBox.warning(self,"Beispielwerkzeuge geladen",str(error))
        profile = tomllib.loads((root/"profiles/step_four_540_16.toml").read_text())
        self.profile = profile
        if profile["controller"]["driver"] != "simulator":
            raise ValueError("Nur Simulation verfügbar")
        self.setWindowTitle("HolzCNC   /   Simulation")
        screen = self.screen().availableGeometry()
        self.resize(min(1160,screen.width()-40),min(760,screen.height()-64))
        self.setStyleSheet("""
            QWidget {background:#162332;color:#e3edf8;font: 11pt 'Segoe UI'}
            QPushButton,QComboBox {background:#293e54;border-radius:6px;padding:8px 13px}
            QPushButton:disabled {background:#223246;color:#8395a7}
            QMenu,QTabBar::tab {background:#293e54;color:#e3edf8;padding:8px}
            QMenu::item {padding:8px 18px}
            QMenu::item:selected,QTabBar::tab:selected {background:#55dfbf;color:#102637}
            QTabWidget::pane {border:1px solid #375570}
            QPushButton:hover {background:#375570}
            #accent {background:#55dfbf;color:#102637;font-weight:bold}
            #brand {font:bold 17pt 'Segoe UI'}
            #coords {font:16pt Consolas;color:#55dfbf}
            QListWidget {background:#101a25;border:none;font:11pt Consolas;padding:8px}
            QListWidget::item:selected {background:#265568;color:white}
            QProgressBar {background:#101a25;text-align:center;border:none}
            QProgressBar::chunk {background:#227665}
        """)
        build(self)
        self.update_models()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.clock = QElapsedTimer()
        self.load(root/"examples/DEMO_80x50.NC")

    def material_demo(self):
        self.load(self.root/"examples/ABTRAG.NC")
        self.mode.setCurrentIndex(1)
        self.planes.setCurrentText("ISO")
        self.change_plane("ISO")

    def material_mode(self,index):
        active = index==1
        self.view.material_mode = active
        self.view.pitch = max(0,self.view.pitch)
        self.legend.setVisible(not active)
        self.model_check.setVisible(not active)
        self.finish_stock.setVisible(active)
        self.view.fit()
        self.refresh()

    def edit_stock(self):
        if self.sim.running:
            self.toggle()
        dialog = StockDialog(self)
        if dialog.exec():
            self.view.removal = Removal(dialog.stock(),self.job_tools,dialog.fallback.currentData())
            self.view.material_key = None
            self.update_stock()
            self.mode.setCurrentIndex(1)
            self.view.fit()
            self.refresh()
        dialog.deleteLater()

    def change_plane(self, plane):
        self.view.set_plane(plane)

    def free_view(self):
        self.planes.blockSignals(True)
        self.planes.setCurrentText("Frei")
        self.planes.blockSignals(False)

    def jog(self, axis, sign):
        self.sim.jog(axis, sign * [.1,1,10][self.step.currentIndex()])
        self.refresh()

    def visibility(self, key, value):
        setattr(self.view, key, value)
        self.view.update()

    def show_machine(self):
        if self.sim.running:
            self.toggle()
        QMessageBox.information(self,"Maschinendaten · Simulation",machine_info(self.profile))

    def report(self):
        if self.sim.running:
            self.toggle()
        report = program_report(self.sim.moves,self.profile)
        if self.job_description:
            report = self.job_description+"\n\n"+report
        QMessageBox.information(self,"Programmprüfung · Simulation",report)

    def seek(self, seconds):
        self.timer.stop()
        self.sim.seek(seconds)
        self.lines.setCurrentRow(-1)
        self.refresh()

    def scrub(self, value):
        self.seek(self.total * (value / self.timeline.maximum()))

    def jump(self, item):
        if self.sim.manual:
            return
        line = self.lines.row(item)+1
        for i,move in enumerate(self.sim.moves):
            if move.line >= line:
                self.seek(self.sim.ends[i-1] if i else 0.)
                return
        self.seek(self.total)

    def edit_tools(self):
        from .tool_editor import ToolEditor
        if self.sim.running:
            self.toggle()
        dialog = ToolEditor(self)
        if dialog.exec():
            self.tools = dialog.tools
        dialog.deleteLater()

    def open_planner(self):
        from .planner import Planner
        if self.sim.running:
            self.toggle()
        dialog = Planner(self)
        if dialog.exec():
            self.apply_plan(dialog.jobs,dialog.source)
        dialog.deleteLater()

    def apply_plan(self,jobs,source):
        self.load_source(self.root/"Jobplan",source,generated=True)
        self.jobs = jobs
        self.plan_button.setText(f"Jobplan bearbeiten · {len(jobs)}")
        self.update_models()

    def update_stock(self):
        stock = self.view.removal.stock
        self.stock_info.setText(f"{stock.width:g} × {stock.height:g} × {stock.thickness:g} mm"
                                f"   ·   Z {stock.top:g} mm")

    def update_models(self):
        self.sources.clear()
        for index,job in enumerate(self.jobs):
            if job.kind not in ("image","model"):
                continue
            kind = "3D" if job.kind=="model" else "Bild"
            item = QListWidgetItem(f"{index+1:02}   {kind}  ·  {job.name}")
            item.setData(Qt.UserRole,index)
            item.setToolTip(job.path)
            self.sources.addItem(item)
        available = self.sources.count()>0
        self.empty.setVisible(not available)
        self.sources.setVisible(available)
        self.edit_source.setVisible(available)
        if available:
            self.sources.setCurrentRow(0)

    def edit_model(self):
        item = self.sources.currentItem()
        if item:
            i = item.data(Qt.UserRole)
            self.import_asset(self.jobs[i].kind=="model",i)

    def import_asset(self, model, index=None):

        if self.sim.running:
            self.toggle()
        pattern = "3D-Modelle (*.stl *.obj)" if model else "Bilder (*.png *.jpg *.jpeg *.bmp *.webp)"
        previous = self.jobs[index] if index is not None else None
        path = self.root/previous.path if previous else None
        if not path or not path.is_file():
            name,_ = QFileDialog.getOpenFileName(self,"Vorlage öffnen",str(self.root/"examples"),pattern)
            if not name:
                return
            path = Path(name)
        try:
            from .import_dialog import ImportDialog
            dialog = ImportDialog(self,path,model,previous)
            if dialog.exec() and dialog.source:
                from .jobs import assemble
                jobs = self.jobs.copy()
                if previous:
                    jobs[index] = dialog.job()
                else:
                    jobs.append(dialog.job())
                self.apply_plan(jobs,assemble(jobs))
                if previous:
                    for row in range(self.sources.count()):
                        if self.sources.item(row).data(Qt.UserRole)==index:
                            self.sources.setCurrentRow(row)
                self.planes.setCurrentText("ISO" if model else "XY")
                self.change_plane("ISO" if model else "XY")
            dialog.deleteLater()
        except (ImportError, OSError, ValueError) as error:
            QMessageBox.warning(self,"Import fehlgeschlagen",str(error))

    def choose(self):
        if self.sim.running:
            self.toggle()
        path, _ = QFileDialog.getOpenFileName(self,"NC öffnen",str(self.root/"examples"),
                                               "NC (*.NC *.nc *.gcode *.tap);;Alle Dateien (*)")
        if path:
            try:
                self.load(Path(path))
            except (OSError, ValueError) as error:
                QMessageBox.warning(self,"Datei nicht geladen",str(error))

    def load(self, path):
        raw = path.read_bytes()
        try:
            source = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            source = raw.decode("cp1252")
        self.load_source(path,source)

    def save_simulation(self):
        if not self.generated:
            return
        if self.sim.running:
            self.toggle()
        name,_ = QFileDialog.getSaveFileName(self,"Simulationsbahn speichern",
                       str(self.generated_path),"Simulationsbahn (*.nc)")
        if not name:
            return
        from PySide6.QtCore import QSaveFile, QIODevice
        target = Path(name)
        if target.suffix.lower() != ".nc":
            QMessageBox.warning(self,"Dateiname","Bitte die Endung .nc verwenden.")
            return
        output = QSaveFile(str(target))
        data = self.generated.encode("utf8")
        if (not output.open(QIODevice.WriteOnly) or output.write(data)!=len(data)
                or not output.commit()):
            QMessageBox.warning(self,"Speichern fehlgeschlagen",output.errorString())

    def load_source(self,path,source,generated=False):
        moves = parse(source)
        snapshot = from_source(source)
        markers = {}
        snapshots = {}
        for n,line in enumerate(source.splitlines(),1):
            if line.startswith("; Job ") and " | " in line:
                markers[n] = line[2:].replace(" | "," · ")
            if line.startswith("; HolzCNC-Werkzeug "):
                saved = from_source(line)
                snapshots[saved.number] = saved
        self.job_labels = {}
        label = ""
        for n in range(1,len(source.splitlines())+1):
            label = markers.get(n,label)
            if label:
                self.job_labels[n] = label
        self.current_job.setVisible(bool(markers))
        self.job_tools = {t.number:t for t in self.tools}
        self.job_description = ""
        if snapshot:
            self.job_description = f"T{snapshot.number:02} · {SHAPES[snapshot.shape]} · Ø {snapshot.diameter:g} mm"
            if snapshot.shape=="bull":
                self.job_description += f" · R {snapshot.corner:g} mm"
            if snapshot.shape=="vee":
                self.job_description += f" · {snapshot.angle:g}°"
            if source.startswith("; HolzCNC - nur Simulation / 3D-Radiuskorrektur"):
                self.job_description += "\n3D-Radiuskorrektur laut Dateikopf enthalten"
            self.job_tools[snapshot.number] = snapshot
        self.job_tools.update(snapshots)
        if markers:
            self.job_description = f"Jobplan · {len(markers)} Schritte"
        self.generated = source if generated else None
        self.generated_path = path.with_name(path.stem+"_simulation.nc")
        self.save_action.setEnabled(generated)
        self.timer.stop()
        if hasattr(self, "sim"):
            self.sim.disconnect()
        self.sim = SimulatorDriver(moves)
        self.view.set_job(self.sim)
        fallback = self.tools[0]
        margin = max(self.job_tools.get(m.tool,fallback).radius for m in moves)
        stock = Stock.around(moves,max(5,margin+2))
        self.view.removal = Removal(stock,self.job_tools,fallback)
        self.view.material_key = None
        self.update_stock()
        self.sim.connect()
        self.total = self.sim.total
        self.filename.setToolTip(str(path))
        self.filename.setText(self.filename.fontMetrics().elidedText(path.name,Qt.ElideMiddle,155))
        self.highlighted = None
        self.lines.clear()
        self.lines.addItems([f"{i:03}  {s}" for i,s in enumerate(source.splitlines(),1)])
        self.refresh()

    def reset(self):
        self.timer.stop()
        self.sim.reset()
        self.refresh()

    def toggle(self):
        self.sim.toggle()
        if self.sim.running:
            self.clock.start()
            self.timer.start()
        else:
            self.timer.stop()
        self.refresh()

    def tick(self):
        self.sim.advance(self.clock.restart()/1000 * [1,5,10][self.speed.currentIndex()])
        if not self.sim.running:
            self.timer.stop()
        self.refresh()

    def refresh(self):
        sim = self.sim
        self.pad.setEnabled(not sim.running and not sim.elapsed and not sim.stopped)
        self.step.setEnabled(self.pad.isEnabled())
        self.jog_hint.setText("Zum Programmstart zurücksetzen." if sim.manual else
                              "Für Handbetrieb zurücksetzen." if not self.pad.isEnabled() else
                              "Pro Klick ein Schritt.")
        self.play.setEnabled(not sim.manual)
        self.play.setText("Pause" if sim.running else "Weiter" if sim.stopped or sim.get_status()=="Pausiert" else "Start")
        self.coords.setText("\n".join(f"{axis} {n:10.3f}" for axis,n in zip("XYZ",sim.position)))
        self.status.setText(f"{sim.get_status()}   ·   {sim.elapsed:.1f} / {self.total:.1f} s")
        fraction = sim.elapsed/self.total
        self.timeline.setEnabled(not sim.manual)
        self.timeline.blockSignals(True)
        self.timeline.setValue(round(fraction*self.timeline.maximum()))
        self.timeline.blockSignals(False)
        self.progress.setValue(int(100*fraction))
        if sim.manual:
            self.status.setText("Handbetrieb · Zum Start zurücksetzen")
        move = sim.moves[min(sim.index,len(sim.moves)-1)]
        active = sim.index < len(sim.moves) and not sim.manual
        self.finish_stock.setEnabled(not sim.manual)
        if self.timer.interval() != (40 if self.view.material_mode else 25):
            self.timer.setInterval(40 if self.view.material_mode else 25)
        if self.view.material_mode:
            self.view.removal.sync(sim)
            self.view.cutter = self.view.removal.cutter(move)
        else:
            self.view.cutter = self.job_tools.get(move.tool)
        tool = f"T{move.tool:02}" if move.tool is not None else "–"
        self.current_job.setText(self.job_labels.get(move.line,''))
        kind = "Verweilzeit" if move.dwell else "Eilgang" if move.rapid else "Vorschub"
        if self.view.cutter:
            cutter = self.view.cutter
            if move.tool not in self.job_tools:
                tool = "Ersatz"
            tool += f" · {cutter.name[:14]} Ø {cutter.diameter:g}"
        if sim.stopped:
            self.details.setText("Programmstopp · Mit Weiter fortsetzen")
        elif active:
            self.details.setText(f"{kind}   {move.feed:g} mm/min     ·     Spindel   {move.rpm:g} U/min   ·   {tool}")
        else:
            if self.view.material_mode and not sim.manual:
                rem = self.view.removal
                if rem.depth.max()==0:
                    self.details.setText("Kein Abtrag · Schnitttiefe und Rohteillage prüfen")
                elif rem.depth.max()>=rem.stock.thickness-1e-6:
                    self.details.setText("Rohteil an mindestens einer Rasterstelle durchtrennt")
                else:
                    self.details.setText("Endzustand · Materialabtrag")
            else:
                self.details.setText("Keine aktive Programmbewegung")
        self.current_job.setToolTip(self.job_labels.get(move.line,""))
        self.details.setToolTip(self.details.text())
        self.line_number.setText(f"Zeile {move.line} / {self.lines.count()}")
        row = move.line-1
        if row != self.highlighted or self.lines.currentRow() == -1:
            from PySide6.QtGui import QColor
            if self.highlighted is not None:
                self.lines.item(self.highlighted).setBackground(QColor("#101a25"))
            self.highlighted = row
            self.lines.item(row).setBackground(QColor("#265568"))
            self.lines.setCurrentRow(row)
            self.lines.scrollToItem(self.lines.item(row))
        self.view.update()
