import tomllib
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QElapsedTimer
from PySide6.QtWidgets import QWidget,QFileDialog,QMessageBox,QListWidgetItem
from .drivers import SimulatorDriver
from .gcode import parse
from .workspaces import build
from .material import Removal, Stock
from .stock_dialog import StockDialog
from .organizer import stock_from_element
from .report import program_report, machine_info
from .tools import library,from_source,DEFAULTS,SHAPES


class Window(QWidget):
    def __init__(self, root):
        super().__init__()
        self.root = root
        self.jobs = []
        self.element_plan_active = False
        self.element_plan_stale = False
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
        self.setWindowTitle("HolzCNC")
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
        self.organizer.changed.connect(self.elements_changed)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.clock = QElapsedTimer()
        self.load_source(None, None)

    def show_material_removal(self):
        self.navigation.button(2).click()
        self.mode.setCurrentIndex(1)

    def material_mode(self,index):
        active = index==1
        self.view.material_mode = active
        self.view.pitch = max(0,self.view.pitch)
        self.legend.setVisible(not active)
        self.model_check.setVisible(not active)
        self.finish_stock.setVisible(active)
        self.view.fit()
        self.refresh()

    def edit_stock(self, show_material=True):
        if self.sim.running:
            self.toggle()
        dialog = StockDialog(self)
        if dialog.exec():
            stock = dialog.stock()
            self.view.removal = Removal(stock, self.job_tools, dialog.fallback.currentData())
            self.view.material_key = None
            self.organizer.set_stock(stock)
            self.update_stock()
            if show_material:
                self.mode.setCurrentIndex(1)
                self.view.fit()
            else:
                self.navigation.button(3).click()
            self.refresh()
        dialog.deleteLater()

    def stock_for(self, moves, fallback):
        node = self.organizer.stock_node()
        if node:
            return stock_from_element(node)
        if not moves:
            return Stock(0, 0, 80, 50)
        if self.auto_stock is None:
            margin = max(self.job_tools.get(move.tool, fallback).radius for move in moves)
            self.auto_stock = Stock.around(moves, max(5, margin + 2))
        return self.auto_stock

    def change_plane(self, plane):
        self.planes.setCurrentText(plane)

    def jog(self, axis, sign):
        self.sim.jog(axis, sign * [.1,1,10][self.step.currentIndex()])
        self.refresh()

    def visibility(self, key, value):
        setattr(self.view, key, value)
        if key == "show_machine":
            self.view.fit()
        else:
            self.view.update()

    def show_machine(self):
        if self.sim.running:
            self.toggle()
        QMessageBox.information(self,"Maschinendaten · Simulation",machine_info(self.profile))

    def report(self):
        if not self.sim.moves:
            QMessageBox.information(self, "Pr\u00fcfbericht", "Zuerst einen Fr\u00e4sjob berechnen oder eine NC-Datei laden.")
            return
        if self.sim.running:
            self.toggle()
        report = self.organizer.envelope.findings(self.sim.moves) + "\n\n" + program_report(self.sim.moves,self.profile)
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

    def place_workspace_views(self, *_):
        programming = self.pages.currentIndex() == 1
        preview = programming and self.program_view.currentIndex() == 1
        self.program_canvas_machine.setVisible(not preview)
        canvas = self.organizer.canvas
        canvas_host = self.program_view_host if programming and not preview else self.organizer.canvas_host
        if canvas_host.indexOf(canvas) < 0:
            canvas_host.addWidget(canvas)
            canvas.show()
        scene_host = self.program_view_host if preview else self.sim_scene_host
        if scene_host.indexOf(self.scene_card) < 0:
            scene_host.addWidget(self.scene_card)
            self.scene_card.show()

    def open_selected_job(self):
        index = self.program_jobs.currentRow()
        if index >= 0:
            self.show_job_planner(index=index)

    def open_planner(self):
        self.show_job_planner()

    def create_element_job(self):
        from .organizer import children
        kinds = {'line', 'surface', 'image', 'model'}
        available = [node for node in children(self.organizer.nodes) if node['kind'] in kinds]
        if not available:
            self.navigation.button(3).click()
            QMessageBox.information(self, 'Fr\u00e4sjob erstellen',
                                    'Zuerst unter Elemente eine Linie zeichnen, '
                                    'ein Bild oder ein 3D-Modell laden.')
            return
        page = self.pages.currentIndex()
        showing_elements = page == 3 or (page == 1 and self.program_view.currentIndex() == 0)
        selected = self.organizer.selected() if showing_elements else None
        picked = [selected] if selected and selected['kind'] in kinds else None
        self.show_job_planner(create=True, picked=picked)

    def show_job_planner(self, *, create=False, picked=None, index=None):
        from .planner import Planner
        if self.sim.running:
            self.toggle()
        dialog = Planner(self)
        try:
            if index is not None:
                dialog.items.setCurrentItem(dialog.items.topLevelItem(index))
                dialog.edit()
            if create and not dialog.element_job(picked=picked):
                return
            if dialog.exec():
                self.organizer.nodes = dialog.nodes
                self.organizer.refresh()
                self.apply_plan(dialog.jobs,dialog.source)
                self.navigation.button(2).click()
        finally:
            dialog.deleteLater()

    def apply_plan(self,jobs,source):
        self.load_source(self.root/"Jobplan",source,generated=True)
        self.jobs = jobs
        self.element_plan_stale = False
        self.element_plan_active = any(j.element_id for j in jobs)
        self.plan_button.setText(f"Jobliste ({len(jobs)})")
        self.update_models()

    def stale_elements(self):
        from .project import job_state
        return any(job_state(j,self.organizer.nodes) in ('stale','missing') for j in self.jobs)

    def elements_changed(self):
        removal = self.view.removal
        stock = self.stock_for(self.sim.moves, removal.fallback)
        stock_changed = stock != removal.stock
        if stock_changed:
            self.view.removal = Removal(stock, self.job_tools, removal.fallback)
            self.view.material_key = None
            self.update_stock()
        self.element_plan_stale = self.element_plan_active and self.stale_elements()
        if self.element_plan_stale:
            if self.sim.running:
                self.timer.stop(); self.sim.toggle()
            self.generated = None
            self.save_action.setEnabled(False)
            self.transfer_action.setEnabled(False)
            self.refresh()
        elif stock_changed:
            self.refresh()

    def edit_machine_envelope(self):
        from .machine_model import edit_envelope
        envelope = edit_envelope(self, self.organizer.envelope)
        if envelope:
            self.set_machine_envelope(envelope)

    def set_machine_envelope(self, envelope):
        self.organizer.envelope = envelope
        canvas = self.organizer.canvas
        canvas.auto_fit = True
        if canvas.isVisible():
            canvas.fit_envelope()
        else:
            canvas.update()
        self.view.envelope = self.machine_view.envelope = envelope
        self.machine_view.update()
        self.view.cache_key = None
        self.view.update()

    def save_project(self):
        from .project import dump_project
        from PySide6.QtCore import QSaveFile, QIODevice
        name,_=QFileDialog.getSaveFileName(self,'Projekt speichern',str(self.root/'Projekt.holzprojekt'),'HolzCNC-Projekt (*.holzprojekt)')
        if not name: return
        if not name.lower().endswith('.holzprojekt'): name += '.holzprojekt'
        try:
            from dataclasses import asdict
            setup = {'envelope': asdict(self.organizer.envelope),
                     'tools': [asdict(tool) for tool in self.tools]}
            raw=dump_project(self.organizer.nodes,self.jobs,setup).encode('utf-8')
            output=QSaveFile(name)
            if not output.open(QIODevice.WriteOnly) or output.write(raw)!=len(raw) or not output.commit(): raise OSError(output.errorString())
        except (ValueError,OSError,TypeError) as error: QMessageBox.warning(self,'Projekt nicht gespeichert',str(error))

    def open_project(self):
        from .project import load_workspace, job_state, migrate_jobs
        from .jobs import assemble
        name,_=QFileDialog.getOpenFileName(self,'Projekt \u00f6ffnen',str(self.root),'HolzCNC-Projekt (*.holzprojekt)')
        if not name: return
        if (self.jobs or self.organizer.nodes) and QMessageBox.question(self,'Projekt \u00f6ffnen','Aktuelles Projekt ersetzen? Ungespeicherte \u00c4nderungen gehen verloren.') != QMessageBox.Yes: return
        try:
            from .machine_model import MachineEnvelope
            from .tools import Tool
            nodes, jobs, setup = load_workspace(Path(name).read_text(encoding='utf-8-sig'))
            envelope = MachineEnvelope.from_profile(self.profile)
            try:
                tools = library(self.tool_path)
            except (OSError, ValueError):
                tools = list(DEFAULTS)
            if setup is not None:
                data = setup['envelope']
                origin = data.get('work_origin')
                envelope = MachineEnvelope(tuple(data['travel']), tuple(origin) if origin is not None else None)
                tools = [Tool(**tool) for tool in setup['tools']]
                if not tools or len({tool.number for tool in tools}) != len(tools):
                    raise ValueError('Werkzeugnummern im Projekt pr\u00fcfen.')
            jobs, _ = migrate_jobs(jobs, self.root, nodes, Path(name).parent)
            self.tools = tools
            self.set_machine_envelope(envelope)
            self.organizer.nodes=nodes; self.organizer.refresh()
            self.jobs=jobs; self.element_plan_active=any(j.element_id for j in jobs)
            self.plan_button.setText(f"Jobliste ({len(jobs)})")
            self.update_models()
            if jobs and not any(job_state(j,nodes) in ('missing','stale') for j in jobs):
                self.apply_plan(jobs,assemble(jobs))
            else:
                self.load_source(None, None)
                if jobs: QMessageBox.information(self,'Projekt ge\u00f6ffnet','Elementreferenzen fehlen oder haben sich ge\u00e4ndert. Betroffene Jobs neu berechnen.')
        except (ValueError,OSError,TypeError,KeyError) as error: QMessageBox.warning(self,'Projekt nicht geladen',str(error))

    def update_stock(self):
        stock = self.view.removal.stock
        self.machine_view.machine_stock = stock
        self.machine_view.update()
        self.stock_info.setText(
            f"{stock.width:g} \u00d7 {stock.height:g} \u00d7 {stock.thickness:g} mm\n"
            f"X {stock.x:g}  Y {stock.y:g}  Z {stock.top:g} mm"
        )

    def update_models(self):
        self.program_jobs.clear()
        for index, job in enumerate(self.jobs, 1):
            self.program_jobs.addItem(f"{index:02}  {job.name}")
        self.program_jobs_hint.setVisible(not self.jobs)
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
        self.program_tabs.setTabVisible(0, available)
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
                self.program_tabs.setCurrentWidget(self.nc_tab)
                self.navigation.button(1).click()
            except (OSError, ValueError) as error:
                QMessageBox.warning(self,"Datei nicht geladen",str(error))

    def load(self, path):
        raw = path.read_bytes()
        try:
            source = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            source = raw.decode("cp1252")
        self.load_source(path,source)
        self.element_plan_active = False
        self.element_plan_stale = False
        self.refresh()

    def export_xpertmill(self):
        from PySide6.QtCore import QIODevice, QSaveFile
        from .xpert_export import import_nc, import_summary

        if not self.sim.moves or (self.element_plan_active and self.stale_elements()):
            QMessageBox.information(self, "XpertMILL", "Zuerst eine aktuelle Bahn berechnen oder laden.")
            return
        folder = self.root / "XpertMILL-Import"
        try:
            data = import_nc(self.loaded_source)
            folder.mkdir(exist_ok=True)
            name, _ = QFileDialog.getSaveFileName(
                self, "NC f\u00fcr XpertMILL bereitstellen", str(folder / "AUFTRAG.NC"), "NC (*.NC *.nc)")
            if not name:
                return
            target = Path(name)
            if target.suffix.lower() != ".nc":
                raise ValueError("Datei mit der Endung .NC speichern.")
            output = QSaveFile(str(target))
            if not output.open(QIODevice.WriteOnly) or output.write(data) != len(data) or not output.commit():
                raise OSError(output.errorString())
            location = (r"\\VBOXSVR\HOLZCNC" + "\\" + target.name
                        if target.parent.resolve() == folder.resolve() else str(target))
            QMessageBox.information(self, "NC bereitgestellt",
                f"{location}\n\nZum Vergleich nach dem G-Code-Import:\n{import_summary(self.sim.moves)}")
        except (ValueError, OSError) as error:
            QMessageBox.warning(self, "XpertMILL-Export", str(error))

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
        moves = parse(source) if source is not None else []
        source = source or ""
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
        self.generated_path = path.with_name(path.stem+"_simulation.nc") if path else self.root/"Simulation.nc"
        self.loaded_source = source
        self.transfer_action.setEnabled(bool(moves))
        self.save_action.setEnabled(generated)
        self.timer.stop()
        if hasattr(self, "sim"):
            self.sim.disconnect()
        self.sim = SimulatorDriver(moves)
        self.view.set_job(self.sim)
        self.machine_view.sim = self.sim
        fallback = self.tools[0]
        self.auto_stock = None
        stock = self.stock_for(moves, fallback)
        self.view.removal = Removal(stock,self.job_tools,fallback)
        self.view.material_key = None
        self.update_stock()
        self.sim.connect()
        self.total = self.sim.total
        self.filename.setToolTip(str(path) if path else "")
        name = path.name if path else "Kein Programm geladen"
        self.filename.setText(self.filename.fontMetrics().elidedText(name, Qt.ElideMiddle, 180))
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
        self.machine_view.update()
        self.pad.setEnabled(not sim.running and not sim.elapsed and not sim.stopped)
        self.step.setEnabled(self.pad.isEnabled())
        self.jog_hint.setText("Zum Programmstart zurücksetzen." if sim.manual else
                              "Für Handbetrieb zurücksetzen." if not self.pad.isEnabled() else
                              "Pro Klick ein Schritt.")
        stale = self.element_plan_active and self.element_plan_stale
        self.play.setEnabled(bool(sim.moves) and not sim.manual and not stale)
        self.play.setText("Pause" if sim.running else "Weiter" if sim.stopped or sim.get_status()=="Pausiert" else "Start")
        self.coords.setText("\n".join(f"{axis} {n:10.3f}" for axis,n in zip("XYZ",sim.position)))
        self.status.setText(f"{sim.get_status()}   ·   {sim.elapsed:.1f} / {self.total:.1f} s")
        fraction = sim.elapsed/self.total if self.total else 0.
        self.timeline.setEnabled(bool(sim.moves) and not sim.manual and not stale)
        self.timeline.blockSignals(True)
        self.timeline.setValue(round(fraction*self.timeline.maximum()))
        self.timeline.blockSignals(False)
        self.progress.setValue(int(100*fraction))
        if stale:
            self.status.setText("Element ge?ndert oder fehlt ? Job neu berechnen")
        elif sim.manual:
            self.status.setText("Handbetrieb · Zum Start zurücksetzen")
        self.finish_stock.setEnabled(bool(sim.moves) and not sim.manual and not stale)
        if not sim.moves:
            self.view.cutter = None
            self.details.setText("Fr\u00e4sjob erstellen oder NC-Datei laden.")
            self.line_number.clear()
            self.view.update()
            return
        move = sim.moves[min(sim.index,len(sim.moves)-1)]
        active = sim.index < len(sim.moves) and not sim.manual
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
