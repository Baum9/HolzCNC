import tomllib
from dataclasses import replace
from pathlib import Path
from PySide6.QtCore import Qt, QElapsedTimer, QSignalBlocker, QTimer
from PySide6.QtWidgets import QWidget,QFileDialog,QMessageBox,QListWidgetItem,QTreeWidgetItem,QMenu
from .drivers import SimulatorDriver
from .gcode import parse
from .workspaces import build
from .material import Removal, Stock
from .stock_dialog import ElementStockDialog, StockDialog
from .organizer import stock_from_element
from .report import program_report, machine_info
from .tools import library,from_source,DEFAULTS,SHAPES
from .work_offsets import BASE_PLATE, BASE_PLATE_THICKNESS, CODES, LEGACY


class Window(QWidget):
    def __init__(self, root, *, installed=False):
        super().__init__()
        self.root = root
        self.installed = installed
        self.project_name = None
        self.jobs = []
        self.element_plan_active = False
        self.element_plan_stale = False
        from .work_offsets import load_offsets, settings_directory

        settings = settings_directory()
        self.data_root = settings if installed else root
        self.project_directory = root
        if installed:
            from PySide6.QtCore import QStandardPaths

            documents = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
            self.project_directory = Path(documents) if documents else settings
        self.tool_path = settings / "tools.json"
        self.offset_path = settings / "work_offsets.json"
        self.previous_offset_path = root / "profiles/work_offsets.json"
        self.work_offset_code = None
        self.legacy_origin = None
        try:
            self.work_offsets = load_offsets(self.offset_path, self.previous_offset_path)
        except (OSError, ValueError) as error:
            self.work_offsets = {}
            QMessageBox.warning(self, "Nullpunkte konnten nicht geladen werden", str(error))
        try:
            source = self.tool_path if self.tool_path.exists() else root / "profiles/tools.json"
            self.tools = library(source)
        except (OSError,ValueError) as error:
            self.tools = list(DEFAULTS)
            QMessageBox.warning(self,"Beispielwerkzeuge geladen",str(error))
        profile = tomllib.loads((root/"profiles/step_four_540_16.toml").read_text(encoding="utf-8"))
        self.profile = profile
        self.support_rail_z = profile["machine"].get("support_rail_z_mm")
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
        self.refresh_machine_tools()
        self.refresh_work_offsets()
        self.update_models()
        self.rebuild_timer = QTimer(self)
        self.rebuild_timer.setSingleShot(True)
        self.rebuild_timer.setInterval(300)
        self.rebuild_timer.timeout.connect(self.rebuild_jobs)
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
        dialog = StockDialog(self) if show_material else ElementStockDialog(self)
        if dialog.exec():
            stock = dialog.stock()
            if show_material:
                fallback = dialog.fallback.currentData()
                on_rails = dialog.on_rails.isChecked()
                reference_xy = None
            else:
                fallback = self.view.removal.fallback
                on_rails = dialog.on_rails
                reference_xy = dialog.picker.reference_xy()
            self.view.removal = Removal(stock, self.job_tools, fallback)
            self.view.material_key = None
            self.organizer.set_stock(stock, on_rails=on_rails, reference_xy=reference_xy)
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
        if self.organizer.base_plate:
            return replace(self.auto_stock, top=self.auto_stock.thickness)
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
        report = "\n\n".join(filter(None, (self.organizer.envelope.findings(self.sim.moves),
                                                self.fixture_report(),
                                                program_report(self.sim.moves, self.profile))))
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

    def create_tool(self):
        if len(self.tools) >= 999:
            QMessageBox.information(self, 'Werkzeug erstellen', 'Alle Werkzeugnummern sind belegt.')
            return
        self.edit_tools(create=True)

    def edit_tools(self, *, create=False):
        from .tool_editor import ToolEditor
        if self.sim.running:
            self.toggle()
        dialog = ToolEditor(self, create=create)
        if dialog.exec():
            self.tools = dialog.tools
            self.refresh_machine_tools()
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

    def open_selected_job(self, item, column=0):
        if item.parent() is not None:
            self.navigation.button(3).click()
            self.organizer.select_id(item.data(0, Qt.UserRole))
        else:
            self.show_job_planner(index=self.program_jobs.indexOfTopLevelItem(item))

    def job_context_menu(self, pos):
        tree = self.program_jobs
        item = tree.itemAt(pos)
        menu = QMenu(tree)
        menu.addAction("Fräsjob erstellen …", self.create_element_job)
        if item is not None:
            tree.setCurrentItem(item)
            if item.parent() is not None:
                ref = item.data(0, Qt.UserRole)
                def show_reference():
                    self.navigation.button(3).click()
                    self.organizer.select_id(ref)
                menu.addAction("Im Elementebrowser anzeigen", show_reference)
            row = tree.indexOfTopLevelItem(item.parent() or item)
            menu.addAction("Job bearbeiten …", lambda: self.show_job_planner(index=row))
            if self.jobs[row].kind == "element":
                menu.addAction("Bahn neu berechnen", lambda: self.rebuild_jobs(row))
        menu.exec(tree.viewport().mapToGlobal(pos))

    def rebuild_jobs(self, selected=None):
        from .jobs import assemble
        from .project import job_state, rebuild_element_job

        nodes = self.organizer.nodes
        jobs = self.jobs.copy()
        changed = False
        try:
            for index, job in enumerate(jobs):
                if index == selected or job_state(job, nodes) == "stale":
                    jobs[index] = rebuild_element_job(job, nodes)
                    changed = True
            restore_plan = self.element_plan_active and self.generated is None
            if (changed or restore_plan) and self.element_plan_active and not any(
                    job_state(j, nodes) == "missing" for j in jobs):
                self.apply_plan(jobs, assemble(jobs))
            elif changed:
                self.jobs = jobs
                self.update_models()
        except (ValueError, OverflowError) as error:
            self.status.setText(str(error))
            if selected is not None:
                QMessageBox.warning(self, "Fräsjob neu berechnen", str(error))

    def open_planner(self):
        self.show_job_planner()

    def create_element_job(self):
        from .organizer import children
        kinds = {'line', 'surface', 'image', 'model'}
        available = [node for node in children(self.organizer.nodes) if node['kind'] in kinds]
        if not available:
            self.navigation.button(3).click()
            QMessageBox.information(self, 'Fr\u00e4sjob erstellen',
                                    'Unter Elemente das Rechtsklickmenü öffnen und eine Linie zeichnen, '
                                    'eine Kontur importieren, ein Bild oder ein 3D-Modell laden.')
            return
        page = self.pages.currentIndex()
        showing_elements = page == 3 or (page == 1 and self.program_view.currentIndex() == 0)
        selected = self.organizer.selected() if showing_elements else None
        picked = [node for node in children([selected]) if node['kind'] in kinds] if selected else None
        self.show_job_planner(create=True, picked=picked)

    def create_model_jobs(self):
        from PySide6.QtWidgets import QInputDialog
        from .organizer import children

        models = [n for n in children(self.organizer.nodes) if n['kind'] == 'model']
        if not models:
            QMessageBox.information(self, "Modellbearbeitung", "Zuerst unter Elemente ein 3D-Modell laden.")
            return
        selected = self.organizer.selected()
        model = next((n for n in children([selected]) if n['kind'] == 'model'), None) if selected else None
        if self.organizer.stock_node() is None:
            if model is None and len(models) > 1:
                names = [f"{i + 1}. {n['name']}" for i, n in enumerate(models)]
                name, ok = QInputDialog.getItem(self, "Rohteil erstellen", "Fertigteil", names, 0, False)
                if not ok:
                    return
                model = models[names.index(name)]
            model = model or models[0]
            if not self.organizer.model_stock(model):
                return
        self.show_job_planner(model_workflow=True, preferred=model['id'] if model else None)

    def show_job_planner(self, *, create=False, picked=None, index=None, model_workflow=False, preferred=None):
        from .planner import Planner
        if self.sim.running:
            self.toggle()
        dialog = Planner(self)
        try:
            if index is not None:
                dialog.items.setCurrentItem(dialog.items.topLevelItem(index))
                if dialog.jobs[index].kind == "element":
                    if dialog.element_job(index):
                        dialog.apply()
                        if dialog.result():
                            self.apply_plan(dialog.jobs, dialog.source)
                    return
                dialog.edit()
            if model_workflow and not dialog.model_jobs(preferred=preferred):
                return
            if create and not dialog.element_job(picked=picked):
                return
            if dialog.exec():
                self.organizer.nodes = dialog.nodes
                self.organizer.refresh()
                self.update_project_elements()
                self.apply_plan(dialog.jobs,dialog.source)
                self.navigation.button(2).click()
        finally:
            dialog.deleteLater()

    def apply_plan(self,jobs,source):
        self.load_source(self.data_root/"Jobplan",source,generated=True)
        self.jobs = jobs
        self.element_plan_stale = False
        self.element_plan_active = any(j.element_id for j in jobs)
        self.plan_button.setText(f"Jobliste ({len(jobs)})")
        self.update_models()
        self.refresh()

    def stale_elements(self):
        from .project import job_state
        return any(job_state(j,self.organizer.nodes) in ('stale','missing') for j in self.jobs)

    def elements_changed(self):
        self.update_project_elements()
        removal = self.view.removal
        stock = self.stock_for(self.sim.moves, removal.fallback)
        stock_changed = stock != removal.stock
        if stock_changed:
            self.view.removal = Removal(stock, self.job_tools, removal.fallback)
            self.view.material_key = None
        self.update_stock()
        # Keep the old simulation locked until the plan is reloaded, including undoing a move.
        self.element_plan_stale = self.element_plan_active and (self.element_plan_stale or self.stale_elements())
        if self.element_plan_stale:
            if self.sim.running:
                self.timer.stop(); self.sim.toggle()
            self.generated = None
            self.save_action.setEnabled(False)
            self.transfer_action.setEnabled(False)
            self.s4m_action.setEnabled(False)
            self.order_action.setEnabled(False)
            self.refresh()
        elif stock_changed:
            self.refresh()
        self.update_job_browser()
        if self.jobs:
            self.rebuild_timer.start()

    @property
    def selected_machine_tool(self):
        return self.machine_tool_combo.currentData()

    def refresh_machine_tools(self):
        combo = self.machine_tool_combo
        selected = self.selected_machine_tool
        with QSignalBlocker(combo):
            combo.clear()
            combo.addItem('Werkzeug auswählen')
            for tool in self.tools:
                combo.addItem(tool.label, tool)
            combo.setCurrentIndex(next((i for i, tool in enumerate(self.tools, 1)
                                        if selected and tool.number == selected.number), 0))
        self.show_machine_tool()

    def show_machine_tool(self):
        tool = self.selected_machine_tool
        self.machine_tool_length.setText('Länge · kein auslesbarer Messwert' if tool else 'Länge · —')
        self.machine_view.mounted_tool = tool
        self.machine_view.update()

    @property
    def base_plate_origin(self):
        return self.work_offsets.get(BASE_PLATE, (0., 0., (self.support_rail_z or 0.) + BASE_PLATE_THICKNESS))

    def refresh_work_offsets(self):
        from .work_offsets import coordinates

        combo = self.machine_offset_combo
        with QSignalBlocker(combo):
            combo.clear()
            combo.addItem('Kein Werkstücknullpunkt')
            if self.legacy_origin is None or self.legacy_origin[0] != BASE_PLATE:
                combo.addItem(f'{BASE_PLATE}  ·  {coordinates(self.base_plate_origin)}', BASE_PLATE)
            for code, position in sorted(self.work_offsets.items()):
                if code in CODES:
                    combo.addItem(f'{code}  ·  {coordinates(position)}', code)
            if self.work_offset_code in CODES and self.work_offset_code not in self.work_offsets:
                combo.addItem(f'{self.work_offset_code}  ·  nicht eingerichtet', self.work_offset_code)
            if self.legacy_origin is not None:
                title, position = self.legacy_origin
                combo.addItem(f'{title or "Alter Projekt-Nullpunkt"}  ·  {coordinates(position)}', LEGACY)
            combo.setCurrentIndex(max(0, combo.findData(self.work_offset_code))
                                  if self.work_offset_code is not None else 0)

    def select_work_offset(self):
        was_on_base_plate = self.organizer.base_plate is not None
        self.work_offset_code = self.machine_offset_combo.currentData()
        self.apply_work_offset(self.organizer.envelope.travel)
        plate_changed = was_on_base_plate != (self.work_offset_code == BASE_PLATE)
        if plate_changed:
            self.organizer.place_models_on_base_plate(self.organizer.nodes)
        self.refresh_stock_on_support(plate_changed=plate_changed)

    def refresh_stock_on_support(self, *, plate_changed=False):
        if self.organizer.align_stock_to_support() or plate_changed:
            selected = self.organizer.selected()
            self.organizer.refresh(selected['id'] if selected else None)
            self.elements_changed()
        else:
            self.update_stock()

    def apply_work_offset(self, travel):
        from .machine_model import MachineEnvelope

        code = self.work_offset_code
        self.organizer.base_plate = None
        if code == BASE_PLATE:
            envelope = MachineEnvelope(travel, work_origins={BASE_PLATE: self.base_plate_origin},
                                       active_origin=BASE_PLATE)
            width, height, _ = MachineEnvelope.from_profile(self.profile).travel
            self.organizer.base_plate = dict(id=None, kind='fixture', name=BASE_PLATE,
                                            offset=(0., 0., 0.),
                                            size=(width, height, BASE_PLATE_THICKNESS))
        elif code == LEGACY and self.legacy_origin is not None:
            name, position = self.legacy_origin
            envelope = MachineEnvelope(travel, position, {name: position} if name else {}, name)
        elif code in self.work_offsets:
            envelope = MachineEnvelope(travel, work_origins={code: self.work_offsets[code]}, active_origin=code)
        else:
            envelope = MachineEnvelope(travel)
        self.set_machine_envelope(envelope)

    def create_work_offset(self):
        self.edit_work_offsets(create=True)

    def edit_work_offsets(self, *, create=False):
        from .work_offsets import edit_base_plate_z, edit_offset, load_offsets, store_offset

        if not create and self.work_offset_code == BASE_PLATE:
            z = edit_base_plate_z(self, self.base_plate_origin[2])
            if z is not None:
                try:
                    self.work_offsets = store_offset(self.offset_path, BASE_PLATE, (0., 0., z),
                                                     self.previous_offset_path)
                except (OSError, ValueError) as error:
                    QMessageBox.warning(self, 'Nullpunkt nicht gespeichert', str(error))
                    return
                self.refresh_work_offsets()
                self.select_work_offset()
            return

        try:
            offsets = load_offsets(self.offset_path, self.previous_offset_path)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, 'Nullpunkte konnten nicht geladen werden', str(error))
            return

        def save(code, position):
            self.work_offsets = store_offset(self.offset_path, code, position, self.previous_offset_path,
                                             create=create)
            if position is not None:
                self.work_offset_code = code
            elif self.work_offset_code == code:
                self.work_offset_code = None
            self.refresh_work_offsets()
            self.select_work_offset()

        active = self.work_offset_code if self.work_offset_code in CODES else None
        edit_offset(self, offsets, active, save, create=create,
                    stock_top=self.organizer.supported_stock_top())

    def edit_machine_envelope(self):
        from .machine_model import edit_travel

        travel = edit_travel(self, self.organizer.envelope.travel)
        if travel:
            self.apply_work_offset(travel)
            self.refresh_stock_on_support()

    def set_machine_envelope(self, envelope):
        self.organizer.envelope = envelope
        self.organizer.update_absolute_positions()
        self.update_job_browser()
        canvas = self.organizer.canvas
        canvas.auto_fit = True
        if canvas.isVisible():
            canvas.fit_envelope()
        else:
            canvas.update()
        self.view.envelope = self.machine_view.envelope = envelope
        offsets = {code: position for code, position in self.work_offsets.items() if code in CODES}
        self.organizer.work_offsets = offsets
        self.view.machine_origins = self.machine_view.machine_origins = offsets
        self.machine_view.update()
        self.view.cache_key = None
        self.view.update()

    def save_project(self):
        from .project import dump_project
        from PySide6.QtCore import QSaveFile, QIODevice
        name,_=QFileDialog.getSaveFileName(self,'Projekt speichern',str(self.project_directory/'Projekt.holzprojekt'),'HolzCNC-Projekt (*.holzprojekt)')
        if not name: return
        if not name.lower().endswith('.holzprojekt'): name += '.holzprojekt'
        try:
            envelope = {'travel': self.organizer.envelope.travel}
            if self.legacy_origin is not None:
                origin_name, position = self.legacy_origin
                envelope.update(work_origin=position, work_origins={origin_name: position} if origin_name else {},
                                active_origin=origin_name)
            setup = {'envelope': envelope, 'work_offset': self.work_offset_code}
            raw=dump_project(self.organizer.nodes,self.jobs,setup).encode('utf-8')
            output=QSaveFile(name)
            if not output.open(QIODevice.WriteOnly) or output.write(raw)!=len(raw) or not output.commit(): raise OSError(output.errorString())
            self.project_name = Path(name).stem
        except (ValueError,OSError,TypeError) as error: QMessageBox.warning(self,'Projekt nicht gespeichert',str(error))

    def create_fixture_plate(self):
        from .plate_dialog import save_plate
        path = save_plate(self)
        if path:
            self.open_project(project_file=path)

    def open_project(self, *, project_file=None):
        from .project import load_workspace, job_state, migrate_jobs
        from .jobs import assemble
        name = project_file
        if name is None:
            name,_=QFileDialog.getOpenFileName(self,'Projekt \u00f6ffnen',str(self.project_directory),'HolzCNC-Projekt (*.holzprojekt)')
        if not name: return
        if (self.jobs or self.organizer.nodes) and QMessageBox.question(self,'Projekt \u00f6ffnen','Aktuelles Projekt ersetzen? Ungespeicherte \u00c4nderungen gehen verloren.') != QMessageBox.Yes: return
        try:
            from .machine_model import MachineEnvelope
            nodes, jobs, setup = load_workspace(Path(name).read_text(encoding='utf-8-sig'))
            envelope = MachineEnvelope.from_profile(self.profile)
            code = None
            legacy = None
            if setup is not None:
                envelope = MachineEnvelope(**setup['envelope'])
                if envelope.work_origin is not None:
                    legacy = (envelope.active_origin, envelope.work_origin)
                code = setup.get('work_offset', LEGACY if legacy else None)
                if code is not None and code not in (*CODES, LEGACY, BASE_PLATE):
                    raise ValueError('Ungültige Nullpunktreferenz im Projekt.')
            jobs, _ = migrate_jobs(jobs, self.root, nodes, Path(name).parent)
            self.legacy_origin = legacy
            self.work_offset_code = code
            self.refresh_work_offsets()
            self.work_offset_code = self.machine_offset_combo.currentData()
            self.apply_work_offset(envelope.travel)
            if code in CODES and code not in self.work_offsets:
                QMessageBox.information(self, 'Werkstücknullpunkt fehlt',
                                        f'{code} ist in der gemeinsamen Nullpunktliste nicht eingerichtet.')
            self.organizer.nodes = nodes
            self.organizer.align_stock_to_support()
            self.organizer.refresh()
            self.update_project_elements()
            self.jobs=jobs; self.element_plan_active=any(j.element_id for j in jobs)
            self.plan_button.setText(f"Jobliste ({len(jobs)})")
            self.update_models()
            if jobs and not any(job_state(j,nodes) in ('missing','stale') for j in jobs):
                self.apply_plan(jobs,assemble(jobs))
            else:
                self.load_source(None, None)
                if jobs and not any(job_state(j,nodes) == "missing" for j in jobs):
                    self.rebuild_jobs()
                elif jobs: QMessageBox.information(self,'Projekt ge\u00f6ffnet','Elementreferenzen fehlen oder haben sich ge\u00e4ndert. Betroffene Jobs neu berechnen.')
            self.project_name = Path(name).stem
        except (ValueError,OSError,TypeError,KeyError) as error: QMessageBox.warning(self,'Projekt nicht geladen',str(error))

    def fixture_report(self):
        from .machine_model import fixture_findings

        return fixture_findings(self.sim.moves, self.organizer.fixtures())

    def update_project_elements(self):
        from itertools import product

        from .machine_view import element_points
        from .organizer import children

        fixtures = []
        elements = []
        corners = []
        for node in self.organizer.fixtures():
            x, y, top = node['offset']
            width, height, thickness = node['size']
            fixtures.append(Stock(x, y, width, height, thickness, top))
        for node in children(self.organizer.nodes):
            if node['kind'] in ('line', 'image', 'surface', 'model'):
                elements.append(node)
                axes = [(min(axis), max(axis)) for axis in zip(*element_points(node))]
                corners.extend(product(*axes))
        self.view.fixtures = self.machine_view.fixtures = tuple(fixtures)
        self.view.elements = self.machine_view.elements = tuple(elements)
        self.view.element_corners = self.machine_view.element_corners = tuple(corners)
        self.view.cache_key = None
        self.view.update()
        self.machine_view.update()

    def update_stock(self):
        stock = self.view.removal.stock
        visible_stock = stock if self.organizer.stock_node() is not None or self.sim.moves else None
        self.organizer.preview_stock = self.view.machine_stock = self.machine_view.machine_stock = visible_stock
        self.organizer.canvas.update()
        self.view.update()
        self.machine_view.update()
        if visible_stock is None:
            self.stock_info.setText("Kein Rohteil im Projekt.")
            return
        x, y, z = self.organizer.envelope.machine_coordinates((stock.x, stock.y, stock.top))
        self.stock_info.setText(
            f"{stock.width:g} × {stock.height:g} × {stock.thickness:g} mm\n"
            f"Absolut X {x:g}  Y {y:g}  Z {z:g} mm"
        )

    def update_job_browser(self):
        from .organizer import children
        from .project import references, job_state

        tree = self.program_jobs
        current = tree.currentItem()
        row = tree.indexOfTopLevelItem(current.parent() or current) if current else -1
        key = current.data(0, Qt.UserRole) if current else None
        collapsed = {i for i in range(tree.topLevelItemCount()) if not tree.topLevelItem(i).isExpanded()}
        tree.clear()
        nodes = {node['id']: node for node in children(self.organizer.nodes)}
        for index, job in enumerate(self.jobs):
            state = job_state(job, self.organizer.nodes)
            status = {"ready": "Berechnet", "stale": "Neu berechnen", "missing": "Element fehlt",
                      "legacy": ""}[state]
            item = QTreeWidgetItem(tree, [f"{index + 1:02}  {job.name}", status])
            if index == row:
                tree.setCurrentItem(item)
            for ref in references(job):
                node = nodes.get(ref)
                values = [f"{v:.3f}" for v in self.organizer.machine_position(node)] if node else []
                child = QTreeWidgetItem(item, [node["name"] if node else "Fehlendes Element", "", *values])
                child.setData(0, Qt.UserRole, ref)
                if node is None:
                    child.setDisabled(True)
                if index == row and key == ref:
                    tree.setCurrentItem(child)
            item.setExpanded(index not in collapsed)
        self.program_jobs_hint.setVisible(not self.jobs)

    def update_models(self):
        self.update_job_browser()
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

    def origin_description(self):
        envelope = self.organizer.envelope
        if envelope.work_origin is None:
            return "Werkstücknullpunkt im Projekt offen"
        coordinates = " · ".join(f"{axis} {value:.3f}" for axis, value in zip("XYZ", envelope.work_origin))
        return f"{envelope.active_origin or 'Werkstücknullpunkt'} ab Maschinenminimum: {coordinates} mm"

    def publish_xp_order(self):
        from .xpert_export import publish_order

        if not self.sim.moves or (self.element_plan_active and self.stale_elements()):
            QMessageBox.information(self, "XP-Übergabe", "Zuerst eine aktuelle Bahn berechnen oder laden.")
            return
        title = (self.project_name if self.generated else None) or self.source_name
        stock_note = "Rohteil-Z-Bezug im Projekt offen"
        if self.organizer.stock_node() is not None:
            stock = self.view.removal.stock
            stock_note = (f"Rohteil im Werkstückbezug: Oberseite Z {stock.top:g} mm, "
                          f"Unterseite Z {stock.top - stock.thickness:g} mm")
        setup = "\n".join(filter(None, (self.origin_description(), stock_note, self.fixture_report())))
        try:
            target = publish_order(self.data_root, title, self.loaded_source, self.sim.moves, setup)
        except (ValueError, OSError) as error:
            QMessageBox.warning(self, "XP-Übergabe", str(error))
            return
        QMessageBox.information(self, "Für XP bereitgestellt",
                                f"{title}\n\n" + rf"\\VBOXSVR\HOLZCNC\{target.name}" +
                                "\n\nBAHN.NC in XpertMILL importieren. AUFTRAG.TXT enthält die Sollwerte.")

    def export_s4m_geometry(self):
        from PySide6.QtCore import QIODevice, QSaveFile
        from PySide6.QtWidgets import QInputDialog
        from .s4m import export_s4m

        if not self.sim.moves or (self.element_plan_active and self.stale_elements()):
            QMessageBox.information(self, "S4M", "Zuerst eine aktuelle Bahn berechnen oder laden.")
            return
        from .work_offsets import coordinates

        origins = [(code, code, position) for code, position in sorted(self.work_offsets.items())
                   if code in CODES]
        if self.work_offset_code == BASE_PLATE:
            origins.append((BASE_PLATE, BASE_PLATE, self.base_plate_origin))
        if self.legacy_origin is not None:
            title, position = self.legacy_origin
            origins.append((LEGACY, title or "Projekt-Nullpunkt", position))
        if not origins:
            QMessageBox.information(self, "S4M-Export",
                                    "Unter Maschine zuerst einen Werkstücknullpunkt einrichten und auswählen.")
            return
        labels = [f"{title} · {coordinates(position)} mm" for _, title, position in origins]
        selected = next((i for i, (code, _, _) in enumerate(origins)
                         if code == self.work_offset_code), 0)
        label, ok = QInputDialog.getItem(
            self, "S4M-Nullpunkt auswählen",
            "Werkstücknullpunkt für den Export bestätigen oder einen anderen auswählen.\n"
            "Werkzeug und Bearbeitungswerte stammen aus der Vorlage.",
            labels, selected, False)
        if not ok:
            return
        origin = origins[labels.index(label)][2]
        try:
            starts = [i for i, line in enumerate(self.loaded_source.splitlines(), 1)
                      if line.startswith("; Job ") and " | " in line]
            data = export_s4m(self.sim.moves, self.root / "profiles" / "s4m",
                              absolute_origin=origin, job_starts=starts)
            name, _ = QFileDialog.getSaveFileName(
                self, "S4M-Geometrie speichern", str(self.data_root / "XpertMILL-Import" / "KONTUR.S4M"),
                "XpertMILL (*.S4M *.s4m)")
            if not name:
                return
            target = Path(name)
            if target.suffix.lower() != ".s4m":
                raise ValueError("Datei mit der Endung .S4M speichern.")
            if target.resolve().is_relative_to((self.root / "profiles" / "s4m").resolve()):
                raise ValueError("Export außerhalb des Vorlagenordners speichern.")
            output = QSaveFile(str(target))
            if not output.open(QIODevice.WriteOnly) or output.write(data) != len(data) or not output.commit():
                raise OSError(output.errorString())
            QMessageBox.information(self, "S4M-Geometrie gespeichert",
                                    f"{target}\n\nKontur und Nullpunkt in XpertMILL gegenprüfen.")
        except (ValueError, OSError) as error:
            QMessageBox.warning(self, "S4M-Export", str(error))

    def export_xpertmill(self):
        from PySide6.QtCore import QIODevice, QSaveFile
        from .xpert_export import import_nc, import_summary

        if not self.sim.moves or (self.element_plan_active and self.stale_elements()):
            QMessageBox.information(self, "XpertMILL", "Zuerst eine aktuelle Bahn berechnen oder laden.")
            return
        folder = self.data_root / "XpertMILL-Import"
        try:
            data = import_nc(self.loaded_source, loaded_moves=self.sim.moves)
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
            resolved_target = target.resolve()
            shared_folder = folder.resolve()
            if resolved_target.is_relative_to(shared_folder):
                guest_path = Path(r"\\VBOXSVR\HOLZCNC") / resolved_target.relative_to(shared_folder)
                location = f"In der XP-VM öffnen:\n{guest_path}"
            else:
                location = f"Auf dem Host gespeichert (außerhalb der XP-Freigabe):\n{target}"
            origin_note = self.origin_description()
            sections = (location, "Zum Vergleich nach dem G-Code-Import:\n" + import_summary(self.sim.moves),
                        origin_note + "\nNullpunkt in XpertMILL separat abgleichen.",
                        self.fixture_report())
            QMessageBox.information(self, "NC bereitgestellt", "\n\n".join(filter(None, sections)))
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
        self.generated_path = path.with_name(path.stem+"_simulation.nc") if path else self.data_root/"Simulation.nc"
        self.loaded_source = source
        self.source_name = path.stem if path else "Auftrag"
        self.order_action.setEnabled(bool(moves))
        self.transfer_action.setEnabled(bool(moves))
        self.s4m_action.setEnabled(bool(moves))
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
            self.status.setText("Element geändert oder fehlt · Bahn ausstehend")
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
